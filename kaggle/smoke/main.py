"""Smoke test on a Kaggle T4: does Qwen3.5-4B load, read the scan and answer?"""

import json
import subprocess
import sys
import time
from pathlib import Path

subprocess.run(
    [sys.executable, "-m", "pip", "install", "-q", "transformers==5.27.1", "pymupdf"],
    check=True,
)

import pymupdf
import torch
import transformers
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL = "Qwen/Qwen3.5-4B"
OUT = Path("/kaggle/working")
INPUT = Path("/kaggle/input")

print("torch", torch.__version__, "transformers", transformers.__version__)
print("gpus", [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])

pdf = next(INPUT.rglob("*.pdf"))
questions = json.loads(next(INPUT.rglob("sample_questions.json")).read_text("utf-8"))

start = time.time()
processor = AutoProcessor.from_pretrained(MODEL)
model = AutoModelForImageTextToText.from_pretrained(
    MODEL, dtype=torch.float16, device_map="cuda:0", attn_implementation="sdpa"
).eval()
print(f"loaded in {time.time() - start:.0f}s")
print("total params", sum(p.numel() for p in model.parameters()))


def generate(content, max_new_tokens):
    inputs = processor.apply_chat_template(
        [{"role": "user", "content": content}],
        tokenize=True,
        add_generation_prompt=True,
        return_dict=True,
        return_tensors="pt",
        enable_thinking=False,
    ).to(model.device)
    begin = time.time()
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    new = output[0, inputs["input_ids"].shape[1] :]
    text = processor.decode(new, skip_special_tokens=True).strip()
    stats = {
        "seconds": round(time.time() - begin, 1),
        "input_tokens": int(inputs["input_ids"].shape[1]),
        "output_tokens": int(new.shape[0]),
    }
    return text, stats


OCR_PROMPT = (
    "Chép lại toàn bộ nội dung trang sách này thành Markdown, đúng nguyên văn tiếng Việt. "
    "Công thức viết bằng LaTeX, bảng viết thành bảng Markdown, với hình vẽ chỉ ghi chú thích. "
    "Không thêm lời giải thích."
)

result = {"ocr": {}, "answers": []}
doc = pymupdf.open(pdf)
for number in (31, 88, 164):
    pix = doc[number - 1].get_pixmap(dpi=200)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    text, stats = generate(
        [{"type": "image", "image": image}, {"type": "text", "text": OCR_PROMPT}], 2000
    )
    result["ocr"][number] = {"text": text, **stats}
    print(f"===== page {number} {stats}\n{text}", flush=True)

# Closed-book answers: the baseline that retrieval has to beat.
for q in questions:
    options = "\n".join(f"{k}. {v}" for k, v in q["options"].items())
    hint = "Có thể có nhiều đáp án đúng." if q["kind"] == "multi" else "Chỉ một đáp án đúng."
    prompt = (
        f"Câu hỏi trắc nghiệm về mạng truyền thông công nghiệp. {hint}\n"
        f"{q['question']}\n{options}\nChỉ trả lời bằng chữ cái của đáp án đúng."
    )
    text, stats = generate([{"type": "text", "text": prompt}], 20)
    result["answers"].append({"id": q["id"], "answer": text, **stats})
    print("Q", q["id"], repr(text), stats, flush=True)

result["peak_gpu_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 2)
print("peak GPU GB", result["peak_gpu_gb"])
(OUT / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")
