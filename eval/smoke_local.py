"""LLM + BM25 only, on the organisers' 10 sample questions: checks memory and latency."""
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import torch
from retrieval import Retriever, load_chunks
from llm import QwenLLM
from solver import Solver

D = ROOT / "data" / "corpus"
t = time.time()
solver = Solver(Retriever(load_chunks(D / "chunks.jsonl")), QwenLLM(str(ROOT / "models" / "qwen")), D / "pages")
print(f"load {time.time()-t:.0f}s, vram {torch.cuda.memory_allocated()/2**30:.1f} GiB", flush=True)
for q in json.loads((ROOT / "data" / "sample_questions.json").read_text("utf-8")):
    out = solver.answer(q["question"], q["options"], q.get("kind"))
    print(q["id"], out["answer"], q.get("answer"), out["method"], out["seconds"], out["probs"], flush=True)
    if out["working"]:
        print(out["working"][-500:])
print(f"peak vram {torch.cuda.max_memory_allocated()/2**30:.1f} GiB, reserved {torch.cuda.max_memory_reserved()/2**30:.1f}")
