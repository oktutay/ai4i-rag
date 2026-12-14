"""Read every textbook page with Qwen3.5-4B (the same model that answers).

One worker process per GPU, pages batched. Output: /kaggle/working/ocr_qwen/pNNN.md
"""

import os
import re
import subprocess
import sys
import time
from pathlib import Path

subprocess.run(
    [sys.executable, "-m", "pip", "install", "-q", "transformers==5.27.1", "pymupdf"], check=True
)

import torch.multiprocessing as mp

MODEL = "Qwen/Qwen3.5-4B"
OUT = Path("/kaggle/working/ocr_qwen")
PROMPT = (
    "Chép lại toàn bộ nội dung trang sách này thành Markdown, đúng nguyên văn tiếng Việt, "
    "giữ nguyên thuật ngữ và tên riêng tiếng Anh. Công thức viết bằng LaTeX trong $...$. "
    "Bảng viết thành bảng Markdown, mỗi hàng một dòng. Với hình vẽ hoặc sơ đồ, viết một dòng "
    "[Hình: mô tả ngắn các khối và mũi tên] rồi chép các chữ trong hình. "
    "Không chèn liên kết ảnh. Không thêm lời giải thích."
)
BATCH = 3
MAX_NEW = 1800


def clean(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # invented image links
    return text.strip()


def worker(rank: int, pages: list[int], pdf: str) -> None:
    os.environ["CUDA_VISIBLE_DEVICES"] = str(rank)
    import pymupdf
    import torch
    from PIL import Image
    from transformers import AutoModelForImageTextToText, AutoProcessor

    processor = AutoProcessor.from_pretrained(MODEL)
    processor.tokenizer.padding_side = "left"
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL, dtype=torch.float16, device_map="cuda:0", attn_implementation="sdpa"
    ).eval()
    doc = pymupdf.open(pdf)

    def render(number):
        pix = doc[number - 1].get_pixmap(dpi=200)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

    def run(batch):
        messages = [
            [{"role": "user", "content": [{"type": "image", "image": render(n)},
                                          {"type": "text", "text": PROMPT}]}]
            for n in batch
        ]
        inputs = processor.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True, return_dict=True,
            return_tensors="pt", padding=True, enable_thinking=False,
        ).to(model.device)
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=MAX_NEW, do_sample=False,
                                 repetition_penalty=1.05)
        new = out[:, inputs["input_ids"].shape[1]:]
        return [processor.decode(row, skip_special_tokens=True) for row in new]

    start = time.time()
    todo = [p for p in pages if not (OUT / f"p{p:03d}.md").exists()]
    for i in range(0, len(todo), BATCH):
        batch = todo[i : i + BATCH]
        try:
            texts = run(batch)
        except Exception as error:  # fall back to one page at a time
            print(f"[gpu{rank}] batch {batch} failed: {error!r}", flush=True)
            torch.cuda.empty_cache()
            texts = [run([n])[0] for n in batch]
        for number, text in zip(batch, texts):
            (OUT / f"p{number:03d}.md").write_text(clean(text), encoding="utf-8")
        print(f"[gpu{rank}] {i + len(batch)}/{len(todo)} pages, {time.time() - start:.0f}s",
              flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    pdf = str(next(Path("/kaggle/input").rglob("*.pdf")))
    # skip the cover and front matter that we never retrieve from
    pages = list(range(4, 7)) + list(range(16, 272))
    import torch

    gpus = max(torch.cuda.device_count(), 1)
    shards = [pages[i::gpus] for i in range(gpus)]
    mp.set_start_method("spawn", force=True)
    procs = [mp.Process(target=worker, args=(r, shards[r], pdf)) for r in range(gpus)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    print("done", len(list(OUT.glob("*.md"))), "pages")
