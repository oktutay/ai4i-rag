"""The organisers' 10 sample questions through the final configuration.

The file ships without a key; the key below is ours, read off the textbook.
"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from retrieval import Encoder, Reranker, Retriever, load_chunks
from llm import QwenLLM
from solver import Solver

KEY = {1: "A", 2: "ABC", 3: "A", 4: "A", 5: "A", 6: "ABC", 7: "A", 8: "A", 9: "A", 10: "B"}
M, D = ROOT / "models", ROOT / "data" / "corpus"
solver = Solver(Retriever(load_chunks(D / "chunks.jsonl"),
                          Encoder(str(M / "embedding"), os.environ.get("EMBED_DEVICE", "cpu")),
                          Reranker(str(M / "reranker"), os.environ.get("AUX_DEVICE", "cuda:0")),
                          cache=D / "vectors.pt"),
                QwenLLM(str(M / "qwen")), D / "pages")
right = 0
for q in json.loads((ROOT / "data" / "sample_questions.json").read_text("utf-8")):
    out = solver.answer(q["question"], q["options"], q.get("kind"))
    ok = "".join(sorted(out["answer"])) == KEY[q["id"]]
    right += ok
    print(q["id"], "".join(out["answer"]), "đúng" if ok else "SAI", out["method"], out["seconds"], out["probs"])
print(f"{right}/10")
