"""Per-option probabilities for every multi-answer question, then a sweep of the acceptance threshold.

Pick the threshold on one set and read it on the other, so it is not fitted to the reported score.
"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from retrieval import Encoder, Reranker, Retriever, load_chunks
from llm import QwenLLM
from solver import Solver

M, D = ROOT / "models", ROOT / "data" / "corpus"
aux = os.environ.get("AUX_DEVICE", "cuda:0")
retriever = Retriever(load_chunks(D / "chunks.jsonl"),
                      Encoder(str(M / "embedding"), os.environ.get("EMBED_DEVICE", "cpu")),
                      Reranker(str(M / "reranker"), aux), cache=D / "vectors.pt")
solver = Solver(retriever, QwenLLM(str(M / "qwen")), D / "pages")
saved = {}
for name in ("eval_questions", "test100_questions"):
    qs = [q for q in json.loads((ROOT / "data" / f"{name}.json").read_text("utf-8")) if q["kind"] == "multi"]
    saved[name] = [{"id": q["id"], "want": q["answer"],
                    "probs": solver.answer(q["question"], q["options"], "multi")["probs"]} for q in qs]
(ROOT / "data" / "multi_probs.json").write_text(json.dumps(saved, ensure_ascii=False), "utf-8")


def correct(row, threshold):
    got = [k for k, p in row["probs"].items() if p >= threshold] or [max(row["probs"], key=row["probs"].get)]
    return sorted(got) == sorted(row["want"])


for t in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.7):
    print(f"t={t:.2f}", "  ".join(f"{n}: {sum(correct(r, t) for r in rows)}/{len(rows)}" for n, rows in saved.items()))
