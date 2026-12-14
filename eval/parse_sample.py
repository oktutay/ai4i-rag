"""Turn the organisers' sample .docx into data/sample_questions.json."""

import json
import re
from pathlib import Path

import docx

ROOT = Path(__file__).resolve().parent.parent

KINDS = {"Chọn 1 đáp án": "single", "Chọn nhiều đáp án": "multi", "Đúng/sai": "truefalse"}


def parse(path: Path) -> list[dict]:
    questions: list[dict] = []
    for paragraph in docx.Document(str(path)).paragraphs:
        text = " ".join(paragraph.text.split())
        if not text:
            continue
        head = re.match(r"Câu (\d+)\.\s*\((.+?)\)\s*(.+)", text)
        if head:
            number, label, stem = head.groups()
            questions.append(
                {"id": int(number), "kind": KINDS[label], "question": stem, "options": {}}
            )
        elif questions:
            # true/false rows hold both options on one line: "A. Đúng B. Sai"
            for letter, option in re.findall(r"([A-F])\.\s*(.+?)(?=\s+[A-F]\.\s|$)", text):
                questions[-1]["options"][letter] = option.strip()
    return questions


if __name__ == "__main__":
    items = parse(ROOT / "Sample-AI4I-Hackathon.docx")
    assert len(items) == 10 and all(len(q["options"]) >= 2 for q in items), items
    out = ROOT / "data" / "sample_questions.json"
    out.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(out, [(q["id"], q["kind"], len(q["options"])) for q in items])
