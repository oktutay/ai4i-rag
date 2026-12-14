r"""Run the evaluation on a local GPU (no Kaggle needed).

    cd <folder>\app   (so imports work)  then:
    python ..\eval\run_local.py D_rag_images        # one config
    python ..\eval\run_local.py all                 # every config (long)
Writes data/report_<config>.json
"""
import json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app")); sys.path.insert(0, str(ROOT / "eval"))
from retrieval import Encoder, Reranker, Retriever, load_chunks
from llm import QwenLLM
from solver import Config, Solver
from run_eval import run_eval

dev = os.environ.get("DEVICE", "cuda:0"); aux = os.environ.get("AUX_DEVICE", "cpu")
M = ROOT / "models"; D = ROOT / "data" / "corpus"
QFILE = os.environ.get("QUESTIONS", "eval_questions")  # or test100_questions
questions = json.loads((ROOT / "data" / f"{QFILE}.json").read_text("utf-8"))
limit = int(os.environ.get("LIMIT", "0"))
if limit:
    questions = questions[::max(1, len(questions) // limit)][:limit]
retriever = Retriever(load_chunks(D / "chunks.jsonl"), Encoder(str(M / "embedding"), os.environ.get("EMBED_DEVICE", aux)),
                      Reranker(str(M / "reranker"), aux), cache=D / "vectors.pt")
llm = QwenLLM(str(M / "qwen"), dev)
CONFIGS = {
    "A_closed_book": Config(strategy="direct", use_rag=False, use_images=False),
    "B_rag_text": Config(strategy="direct", use_images=False, option_queries=False),
    "C_rag_text_optq": Config(strategy="direct", use_images=False),
    "D_rag_images": Config(strategy="direct", use_images=True),
    "E_auto": Config(strategy="auto"),
    "F_per_option_text": Config(strategy="per_option", use_images=False),
}
names = list(CONFIGS) if sys.argv[1:] == ["all"] else sys.argv[1:] or ["E_auto"]
for name in names:
    t = time.time()
    rep = run_eval(Solver(retriever, llm, D / "pages", CONFIGS[name]), questions, name)
    rep["n"] = len(questions); rep["wall_s"] = round(time.time() - t)
    (ROOT / "data" / f"report_{QFILE}_{name}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), "utf-8")
