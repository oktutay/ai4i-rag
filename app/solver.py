"""Question -> evidence -> answer letters with a confidence per option."""

import re
import time

import calc
from dataclasses import dataclass
from pathlib import Path

LETTERS = "ABCDEF"


@dataclass
class Config:
    strategy: str = "auto"  # "direct", "per_option", or "auto" (per_option for multi)
    use_rag: bool = True
    use_calculator: bool = True
    use_images: bool = False  # page images made Qwen3.5 answer at random (see HANDOFF)
    option_queries: bool = True  # also retrieve for "question + option"
    max_chunks: int = 7
    max_images: int = 2
    multi_threshold: float = 0.3  # swept with eval/tune_multi.py: misses are under-selection


def guess_kind(question: str, options: dict[str, str]) -> str:
    values = {v.strip(" .").lower() for v in options.values()}
    if values == {"đúng", "sai"}:
        return "truefalse"
    if re.search(r"(?i)chọn nhiều|nhiều đáp án|những\b.*\bnào", question):
        return "multi"
    return "single"


def needs_calculation(question: str, options: dict[str, str]) -> bool:
    text = question + " " + " ".join(options.values())
    return bool(
        re.search(r"\d\s*(k|M|G)?(bit|byte|baud|Hz|m\b|km|s\b|ms|µs|μs)", text)
        and re.search(r"(?i)bao nhiêu|tính|tỷ số|tỉ số|xác định|giá trị", question)
    )


class Solver:
    def __init__(self, retriever, llm, pages_dir: Path, config: Config | None = None):
        self.retriever = retriever
        self.llm = llm
        self.pages_dir = Path(pages_dir)
        self.config = config or Config()

    # -- evidence ---------------------------------------------------------

    def evidence(self, question: str, options: dict[str, str], kind: str) -> list[dict]:
        main = self.retriever.search(question + " " + " ".join(options.values()), k=4)
        ranked = [chunk for chunk, _ in main]
        if self.config.option_queries and kind != "truefalse":
            extra = [self.retriever.search(f"{question} {text}", k=2) for text in options.values()]
            # best hit of every option first, then the second hits
            for depth in range(2):
                ranked += [hits[depth][0] for hits in extra if len(hits) > depth]
        unique = {chunk["id"]: chunk for chunk in ranked}
        return list(unique.values())[: self.config.max_chunks]

    def _content(self, chunks: list[dict], instruction: str) -> list[dict]:
        content = []
        if self.config.use_images:
            from PIL import Image

            pages = list(dict.fromkeys(p for c in chunks for p in c["pages"]))
            for page in pages[: self.config.max_images]:
                image = Image.open(self.pages_dir / f"p{page:03d}.jpg").convert("RGB")
                content.append({"type": "image", "image": image})
        passages = "\n\n".join(
            f"[Trang {c['book_page']} - {c['section']}]\n{c['text']}" for c in chunks
        )
        note = (
            "Các ảnh ở trên là trang gốc của giáo trình; khi chữ trích bên dưới khác ảnh "
            "(công thức, bảng, hình) thì tin ảnh.\n\n" if content else ""
        )
        head = f"{note}Trích giáo trình Mạng truyền thông công nghiệp:\n{passages}\n\n" if chunks else ""
        content.append({"type": "text", "text": head + instruction})
        return content

    # -- question from a screenshot ---------------------------------------

    def read_image(self, image) -> str:
        """Transcribe a screenshot of a question. One image and a short instruction only:
        the model reads that reliably (it fails on images mixed with long passages)."""
        instruction = (
            "Chép lại nguyên văn câu hỏi trắc nghiệm và các phương án trong ảnh. Trước hết là câu hỏi "
            "(giữ nhãn trong ngoặc nếu có, ví dụ (Chọn nhiều đáp án)), sau đó mỗi phương án một dòng "
            "dạng 'A. nội dung'. Nếu các phương án không có chữ cái thì đánh A, B, C, D theo thứ tự. "
            "Không trả lời câu hỏi, không thêm gì khác."
        )
        content = [{"type": "image", "image": image}, {"type": "text", "text": instruction}]
        return self.llm.generate(content, max_new_tokens=500).replace("**", "")

    # -- strategies -------------------------------------------------------

    @staticmethod
    def _listing(options: dict[str, str]) -> str:
        return "\n".join(f"{k}. {v}" for k, v in options.items())

    def _direct(self, question, options, chunks):
        content = self._content(chunks, (
            f"Câu hỏi: {question}\n{self._listing(options)}\n\n"
            "Chọn một đáp án đúng nhất. Chỉ trả lời bằng một chữ cái."
        ))
        probs = self.llm.choice_probs(content, list(options))
        return [max(probs, key=probs.get)], probs

    def _per_option(self, question, options, chunks, kind):
        probs = {}
        for letter, text in options.items():
            content = self._content(chunks, (
                f"Câu hỏi: {question}\nCác đáp án:\n{self._listing(options)}\n\n"
                f"Xét riêng đáp án {letter}: \"{text}\". Đáp án này có phải là đáp án đúng "
                "của câu hỏi không? Chỉ trả lời Đúng hoặc Sai."
            ))
            probs[letter] = self.llm.choice_probs(content, ["Đúng", "Sai"])["Đúng"]
        best = max(probs, key=probs.get)
        if kind == "multi":
            return [k for k, p in probs.items() if p >= self.config.multi_threshold] or [best], probs
        return [best], probs

    def _ensemble(self, question, options, chunks, kind):
        """Same model, three views: two option orders plus per-option judging. No extra weights."""
        _, forward = self._direct(question, options, chunks)
        flipped = dict(zip(options, list(options.values())[::-1]))
        _, raw = self._direct(question, flipped, chunks)
        backward = dict(zip(list(options)[::-1], (raw[k] for k in options)))
        _, judged = self._per_option(question, options, chunks, kind)
        total = sum(judged.values()) or 1.0
        probs = {k: (forward[k] + backward[k] + judged[k] / total) / 3 for k in options}
        return [max(probs, key=probs.get)], probs

    def _calculate(self, question, options, chunks):
        content = self._content(chunks, (
            f"Bài tập: {question}\n{self._listing(options)}\n\n"
            "Giải ngắn gọn: nêu công thức lấy từ giáo trình, thay số, đổi đơn vị cẩn thận, "
            "tính kết quả. Dòng cuối cùng ghi đúng dạng: Đáp án: <chữ cái>"
        ))
        working = self.llm.generate(content, max_new_tokens=600)
        found = re.findall(r"Đáp án\s*:?\s*\**\s*([A-F])\b", working)
        if found and found[-1] in options:
            return [found[-1]], {k: float(k == found[-1]) for k in options}, working
        return (*self._direct(question, options, chunks), working)

    # -- entry point ------------------------------------------------------

    def answer(self, question: str, options: dict[str, str], kind: str | None = None,
               excluded: tuple[str, ...] = (), ensemble: bool = False) -> dict:
        start = time.time()
        kind = kind or guess_kind(question, options)
        live = {k: v for k, v in options.items() if k not in excluded}
        exact = calc.solve(question, live) if kind == "single" and self.config.use_calculator else None
        if exact:
            letter, which = exact
            return {
                "answer": [letter], "probs": {k: float(k == letter) for k in live}, "kind": kind,
                "method": f"calculator:{which}", "working": None, "sources": [],
                "seconds": round(time.time() - start, 1),
            }
        chunks = self.evidence(question, options, kind) if self.config.use_rag else []
        live = {k: v for k, v in options.items() if k not in excluded}
        working = None
        if kind != "multi" and needs_calculation(question, live):
            method = "calculate"
            answer, probs, working = self._calculate(question, live, chunks)
        elif kind != "multi" and (ensemble or self.config.strategy == "ensemble"):
            method = "ensemble"
            answer, probs = self._ensemble(question, live, chunks, kind)
        elif self.config.strategy == "per_option" or (
            self.config.strategy == "auto" and kind == "multi"
        ):
            method = "per_option"
            answer, probs = self._per_option(question, live, chunks, kind)
        else:
            method = "direct"
            answer, probs = self._direct(question, live, chunks)
        return {
            "answer": answer,
            "probs": {k: round(v, 3) for k, v in probs.items()},
            "kind": kind,
            "method": method,
            "working": working,
            "sources": [
                {"book_page": c["book_page"], "pdf_page": c["pages"][0], "section": c["section"],
                 "text": c["text"]}
                for c in chunks
            ],
            "seconds": round(time.time() - start, 1),
        }
