"""Small package without model weights (the GPU machine downloads them) and without any key."""
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "ai4i_slim.zip"
items = ["app", "prep", "eval", "data/corpus", "data/eval_questions.json", "data/sample_questions.json",
         "kaggle/smoke", "kaggle/ocr", "kaggle/evalrun", "Dockerfile", "docker-compose.yml",
         "docker-compose.local.yml", ".dockerignore", ".gitignore", "requirements.txt", "PLAN.md",
         "HANDOFF.md", "HUONG_DAN_MAY_GPU.md", "start_gpu.bat", "setup_kaggle.bat"]
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for item in items:
        base = ROOT / item
        for f in ([base] if base.is_file() else sorted(base.rglob("*"))):
            if f.is_file() and "__pycache__" not in str(f) and f.name not in ("vectors.pt", "access_key.txt"):
                z.write(f, "ai4i/" + f.relative_to(ROOT).as_posix())
print(OUT, round(OUT.stat().st_size / 1e6, 1), "MB")
