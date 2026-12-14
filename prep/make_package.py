"""Zip everything a GPU machine needs (no credentials, no Kaggle files)."""
import sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1])
include = ["app", "prep", "eval", "data/corpus", "data/eval_questions.json", "data/sample_questions.json",
           "models", "Dockerfile", "docker-compose.yml", "docker-compose.local.yml", ".dockerignore",
           "requirements.txt", "PLAN.md", "HANDOFF.md", "HUONG_DAN_MAY_GPU.md", "start_gpu.bat", "setup_kaggle.bat",
           "tools/cloudflared.exe", "kaggle/smoke", "kaggle/ocr", "kaggle/evalrun", "data/ocr_qwen", "data/ocr_tesseract", ".gitignore"]
skip = ("__pycache__", "vectors.pt", "access_key", ".pyc")
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
    for item in include:
        base = ROOT / item
        for f in ([base] if base.is_file() else sorted(base.rglob("*"))):
            if f.is_file() and not any(s in str(f) for s in skip):
                z.write(f, "ai4i/" + f.relative_to(ROOT).as_posix())
print("done", out, round(out.stat().st_size / 1e9, 1), "GB")
