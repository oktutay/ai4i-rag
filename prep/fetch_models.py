"""Download the three models into ./models (needs internet; run once)."""

from pathlib import Path

from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parent.parent
MODELS = {
    "qwen": "Qwen/Qwen3.5-4B",
    "embedding": "AITeamVN/Vietnamese_Embedding_v2",
    "reranker": "AITeamVN/Vietnamese_Reranker",
}

for folder, repo in MODELS.items():
    target = ROOT / "models" / folder
    # the ONNX copy of the embedder is 2 GB we do not use
    snapshot_download(repo, local_dir=target, ignore_patterns=["onnx/*", "*.gguf", "*.onnx*"])
    print(folder, "ok")
