"""Build the runtime corpus: chunks.jsonl plus one JPEG per scanned page.

Uses the VLM OCR (data/ocr_qwen/pNNN.md) where it exists, else Tesseract.

    python prep/build_corpus.py
"""

import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "Data-AI4I-Hackathon.pdf"
SOURCES = [(ROOT / "data" / "ocr_qwen", ".md"), (ROOT / "data" / "ocr_tesseract", ".txt")]
OUT = ROOT / "data" / "corpus"

PAGE_OFFSET = 15  # PDF page 31 is printed page 16
SKIP_PAGES = set(range(1, 4)) | set(range(7, 16))  # cover and tables of contents
CHUNK_WORDS = 220
OVERLAP_WORDS = 50


def clean_vlm(text: str) -> str:
    """Drop the empty-table loops the VLM falls into on figure pages."""
    kept, last = [], None
    for line in text.splitlines():
        if re.fullmatch(r"[\s|]*", line) and line.strip():  # a row of bare pipes
            continue
        if line == last and line.strip():
            continue
        kept.append(line[:1500])
        last = line
    return "\n".join(kept)


def page_text(number: int) -> str:
    tess = (ROOT / "data" / "ocr_tesseract" / f"p{number:03d}.txt")
    tess_text = tess.read_text(encoding="utf-8") if tess.exists() else ""
    vlm = ROOT / "data" / "ocr_qwen" / f"p{number:03d}.md"
    if vlm.exists():
        cleaned = clean_vlm(vlm.read_text(encoding="utf-8"))
        # a collapsed page is far shorter than the Tesseract reading of the same page
        if len(cleaned) >= 0.5 * len(tess_text):
            return cleaned
        print(f"page {number}: VLM text unusable, using Tesseract")
    if tess_text:
        return tess_text
    raise FileNotFoundError(f"no OCR text for page {number}")


def body_lines(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    lines = [line for line in lines if not line.startswith("```")]
    # a running head is the printed page number plus the chapter/section title
    if any(re.fullmatch(r"\d{1,3}", line) for line in lines[:2]):
        lines = lines[2:]
    return lines


def section_paths(doc: pymupdf.Document) -> dict[int, str]:
    stack: list[str] = []
    starts: dict[int, str] = {}
    for level, title, page in doc.get_toc():
        stack = stack[: level - 1] + [" ".join(title.split())]
        starts[page] = " > ".join(stack)
    paths, current = {}, ""
    for number in range(1, doc.page_count + 1):
        current = starts.get(number, current)
        paths[number] = current
    return paths


def chunk(lines: list[tuple[int, str]]) -> list[tuple[list[int], str]]:
    """Group (page, line) pairs into overlapping chunks of about CHUNK_WORDS."""
    chunks, window, size, fresh = [], [], 0, 0
    for page, line in lines:
        window.append((page, line))
        size += len(line.split())
        fresh += 1
        if size >= CHUNK_WORDS:
            chunks.append(window)
            keep, kept = [], 0
            for item in reversed(window):
                if kept >= OVERLAP_WORDS:
                    break
                keep.append(item)
                kept += len(item[1].split())
            window, size, fresh = keep[::-1], kept, 0
    if fresh:
        chunks.append(window)
    return [
        (sorted({p for p, _ in part}), "\n".join(line for _, line in part)) for part in chunks
    ]


def main() -> None:
    (OUT / "pages").mkdir(parents=True, exist_ok=True)
    with pymupdf.open(PDF) as doc:
        sections = section_paths(doc)
        stream = []
        for index, page in enumerate(doc):
            number = index + 1
            image = OUT / "pages" / f"p{number:03d}.jpg"
            if not image.exists():
                page.get_pixmap(dpi=150, colorspace=pymupdf.csGRAY).save(image, jpg_quality=80)
            if number not in SKIP_PAGES:
                stream += [(number, line) for line in body_lines(page_text(number))]
    records = [
        {
            "id": i,
            "pages": pages,
            "book_page": pages[0] - PAGE_OFFSET,
            "section": sections[pages[0]],
            "text": text,
        }
        for i, (pages, text) in enumerate(chunk(stream))
    ]
    with open(OUT / "chunks.jsonl", "w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"{len(records)} chunks, {len(list((OUT / 'pages').glob('*.jpg')))} page images")


if __name__ == "__main__":
    main()
