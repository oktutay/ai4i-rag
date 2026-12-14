"""Baseline sweep of the solver on data/eval_questions.json (Kaggle T4)."""
import json, subprocess, sys, time
from pathlib import Path

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==5.27.1"], check=True)

CODE = next(Path("/kaggle/input").rglob("solver.py")).parent
ROOT = CODE.parent
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(ROOT / "eval"))

from huggingface_hub import snapshot_download
from retrieval import Encoder, Reranker, Retriever, load_chunks
from llm import QwenLLM
from solver import Config, Solver
from run_eval import run_eval

MODELS = Path("/kaggle/temp/models")  # not in /kaggle/working, or it becomes 13 GB of output
for name, repo in {"qwen": "Qwen/Qwen3.5-4B", "embedding": "AITeamVN/Vietnamese_Embedding_v2",
                   "reranker": "AITeamVN/Vietnamese_Reranker"}.items():
    snapshot_download(repo, local_dir=MODELS / name, ignore_patterns=["onnx/*", "*.onnx*", "*.gguf"])

DATA = next(Path("/kaggle/input").rglob("chunks.jsonl")).parent
questions = json.loads(next(Path("/kaggle/input").rglob("eval_questions.json")).read_text("utf-8"))
t = time.time()
retriever = Retriever(load_chunks(DATA / "chunks.jsonl"), Encoder(str(MODELS / "embedding"), "cuda:1"),
                      Reranker(str(MODELS / "reranker"), "cuda:1"))
llm = QwenLLM(str(MODELS / "qwen"), "cuda:0")
print(f"models ready in {time.time()-t:.0f}s", flush=True)

hard = lambda q: q["kind"] != "single" or q["calc"] or q["id"] % 3 == 0
CONFIGS = {
    "E_auto":            (Config(strategy="auto", use_images=False), None),
    "D_auto_images":     (Config(strategy="auto"), hard),
    "F_per_option_text": (Config(strategy="per_option", use_images=False), lambda q: q["kind"] != "single"),
}
reports = {}
for label, (cfg, pick) in CONFIGS.items():
    qs = [q for q in questions if pick is None or pick(q)]
    t = time.time()
    reports[label] = run_eval(Solver(retriever, llm, DATA / "pages", cfg), qs, label)
    reports[label]["n"] = len(qs); reports[label]["wall_s"] = round(time.time() - t)
    Path("/kaggle/working/report.json").write_text(json.dumps(reports, ensure_ascii=False, indent=1), "utf-8")
print("done")
