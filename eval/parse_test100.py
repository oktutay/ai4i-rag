"""bo-test-ai4industry-100-cau.docx -> data/test100_questions.json"""
import json, random, re, zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
KIND = {"single_choice": "single", "multi-answer": "multi", "true_false": "truefalse"}

xml = zipfile.ZipFile(ROOT.parent / "bo-test-ai4industry-100-cau.docx").read("word/document.xml")
tables = [
    [["".join(x.text or "" for x in c.iterfind(".//w:t", NS)).strip() for c in r.findall("w:tc", NS)]
     for r in t.findall("w:tr", NS)]
    for t in ET.fromstring(xml).iterfind(".//w:tbl", NS)
]
keys = {row[0]: row for row in tables[2][1:]}
out = []
for row in tables[1][1:]:
    qid, kind, level, question, *texts = row
    kind = KIND[kind]
    options = {k: v for k, v in zip("ABCD", texts) if v and v != "-"}
    key = keys[qid]
    if kind == "truefalse" and {v.lower() for v in options.values()} != {"đúng", "sai"}:
        options = {"A": "Đúng", "B": "Sai"}
    raw = key[1].strip()
    if raw.lower() in ("đúng", "sai"):
        answer = [k for k, v in options.items() if v.lower() == raw.lower()]
    else:
        answer = sorted(set(re.findall(r"\b[A-D]\b", raw)))
    assert answer and set(answer) <= set(options), (qid, raw, options)
    if kind != "truefalse":  # the document puts the right answer first far too often
        order = list(options.items())
        random.Random(qid).shuffle(order)
        remap = {old: new for new, (old, _) in zip("ABCD", order)}
        options = {new: text for new, (_, text) in zip("ABCD", order)}
        answer = sorted(remap[a] for a in answer)
    page = re.search(r"Trang\s*(\d+)", key[4])
    out.append({"id": qid, "kind": kind, "calc": False, "level": level, "question": question,
                "options": options, "answer": answer,
                "book_page": int(page.group(1)) if page else None, "evidence": key[5]})
(ROOT / "data" / "test100_questions.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print(len(out), Counter(q["kind"] for q in out))
for kind in ("single", "multi", "truefalse"):
    print(kind, Counter("".join(q["answer"]) for q in out if q["kind"] == kind))
print("no page:", sum(q["book_page"] is None for q in out))
