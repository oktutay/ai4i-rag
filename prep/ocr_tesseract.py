"""First-pass OCR of the scanned textbook (CPU, offline).

Writes data/ocr_tesseract/pNNN.txt, one file per PDF page. Re-running skips
pages that already exist.

    python prep/ocr_tesseract.py
"""

import os

os.environ.setdefault("OMP_THREAD_LIMIT", "1")  # one thread per worker process

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pymupdf

from vn_text import repair

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "Data-AI4I-Hackathon.pdf"
TESSDATA = ROOT / "data" / "tessdata"
OUT = ROOT / "data" / "ocr_tesseract"


def ocr_page(index: int) -> int:
    target = OUT / f"p{index + 1:03d}.txt"
    if not target.exists():
        with pymupdf.open(PDF) as doc:
            page = doc[index]
            textpage = page.get_textpage_ocr(
                language="vie+eng", dpi=300, full=True, tessdata=str(TESSDATA)
            )
            text = repair(page.get_text(textpage=textpage))
        tmp = target.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(target)
    return index


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(PDF) as doc:
        total = doc.page_count
    with ProcessPoolExecutor(max_workers=4) as pool:
        for done, _ in enumerate(pool.map(ocr_page, range(total)), 1):
            if done % 25 == 0 or done == total:
                print(f"{done}/{total}", flush=True)


if __name__ == "__main__":
    main()
