"""Render questions as screenshots and post them to a running server.

    python eval/test_screenshots.py OUT_DIR [--render-only]

Each question is also posted as pasted text, so the image path can be compared with the text path.
Five layouts are used in turn. Our own answer key is used for the 10 sample questions.
"""
import base64, html, json, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
URL = "http://127.0.0.1:9007"
LABELS = {"single": "Chọn 1 đáp án", "multi": "Chọn nhiều đáp án", "truefalse": "Đúng/sai"}
SAMPLE_KEY = {1: "A", 2: "ABC", 3: "A", 4: "A", 5: "A", 6: "ABC", 7: "A", 8: "A", 9: "A", 10: "B"}
LAYOUTS = ("chữ cái + nhãn", "chữ cái, không nhãn, nền tối", "nút chọn, có nhãn",
           "giao diện thi có đồng hồ", "nút chọn, không nhãn")


def page(q, number, layout):
    dark = layout == 1
    letters = layout in (0, 1, 3)
    label = f"({LABELS[q['kind']]}) " if layout in (0, 2, 3) else ""
    mark = "" if letters else f'<span class="box {"sq" if q["kind"] == "multi" else ""}"></span>'
    rows = "".join(
        f'<div class="opt">{mark}{k + ". " if letters else ""}{html.escape(v)}</div>'
        for k, v in q["options"].items())
    top = bottom = ""
    if layout == 3:
        top = ('<div class="bar"><b>AI4Industry 2026</b><span>Vòng 1 · Đội 07</span>'
               '<span>Thời gian còn lại 01:20</span></div>')
        bottom = '<div class="nav"><button>← Câu trước</button><button>Nộp câu trả lời</button></div>'
    colors = "background:#16181d;color:#e8e8e8" if dark else "background:#fff;color:#111"
    return f"""<!doctype html><meta charset="utf-8"><style>
body{{{colors};font:19px/1.5 Arial,sans-serif;margin:0;padding:28px;width:840px}}
.q{{font-weight:bold;margin-bottom:16px}} .opt{{border:1px solid #8886;border-radius:8px;padding:10px 14px;margin:8px 0}}
.box{{display:inline-block;width:15px;height:15px;border:2px solid #888;border-radius:50%;margin-right:12px}}
.sq{{border-radius:3px}} .bar{{display:flex;justify-content:space-between;font-size:15px;color:#667;
border-bottom:1px solid #ccc;padding-bottom:10px;margin-bottom:18px}}
.nav{{display:flex;justify-content:space-between;margin-top:18px}}</style>
{top}<div class="q">Câu {number}. {label}{html.escape(q['question'])}</div>{rows}{bottom}"""


def render(q, number, layout, out: Path) -> Path:
    png = out / f"{number:03d}.png"
    source = out / f"{number:03d}.html"
    source.write_text(page(q, number, layout), "utf-8")
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    f"--user-data-dir={out / 'chrome'}", "--window-size=900,1400",
                    f"--screenshot={png}", source.as_uri()], check=True, capture_output=True, timeout=60)
    image = Image.open(png).convert("RGB")
    background = Image.new("RGB", image.size, image.getpixel((image.width - 1, image.height - 1)))
    bottom = ImageChops.difference(image, background).getbbox()[3]
    image.crop((0, 0, image.width, min(image.height, bottom + 28))).save(png)
    return png


def post(body):
    request = urllib.request.Request(URL + "/api/solve", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    start = time.time()
    try:
        out = json.load(urllib.request.urlopen(request, timeout=300))
    except urllib.error.HTTPError as error:
        out = {"error": error.code, **json.load(error)}
    out["wall"] = round(time.time() - start, 1)
    return out


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    data = ROOT / "data"
    sample = json.loads((data / "sample_questions.json").read_text("utf-8"))
    questions = [("mau", q, SAMPLE_KEY[q["id"]]) for q in sample]
    questions += [("test100", q, "".join(sorted(q["answer"])))
                  for q in json.loads((data / "test100_questions.json").read_text("utf-8"))]
    rows = []
    for number, (bank, q, key) in enumerate(questions, 1):
        layout = (number - 1) % len(LAYOUTS)
        png = render(q, number, layout, out)
        if "--render-only" in sys.argv:
            continue
        image = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
        shot = post({"image": image})
        text = f"Câu {number}. ({LABELS[q['kind']]}) {q['question']}\n" + "\n".join(
            f"{k}. {v}" for k, v in q["options"].items())
        typed = post({"text": text})
        row = {
            "number": number, "bank": bank, "id": q["id"], "layout": LAYOUTS[layout],
            "kind": q["kind"], "key": key,
            "image_answer": "".join(sorted(shot.get("answer", []))), "image_kind": shot.get("kind"),
            "text_answer": "".join(sorted(typed.get("answer", []))),
            "image_seconds": shot["wall"], "text_seconds": typed["wall"],
            "options_read": len(shot.get("options", {})), "options_true": len(q["options"]),
            "error": shot.get("detail"), "read_text": shot.get("read_text"),
        }
        rows.append(row)
        (out / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")
        print(number, row["layout"], "key", key, "ảnh", row["image_answer"], "chữ", row["text_answer"],
              f"{row['image_seconds']}s", row["error"] or "", flush=True)
    if not rows:
        return
    for name in LAYOUTS + (None,):
        part = [r for r in rows if name in (None, r["layout"])]
        times = sorted(r["image_seconds"] for r in part)
        print(f"{name or 'TỔNG'}: ảnh {sum(r['image_answer'] == r['key'] for r in part)}/{len(part)}, "
              f"chữ {sum(r['text_answer'] == r['key'] for r in part)}/{len(part)}, "
              f"sai loại câu {sum(r['image_kind'] != r['kind'] for r in part)}, "
              f"giây trung vị {times[len(times) // 2]}, lâu nhất {times[-1]}")


if __name__ == "__main__":
    main()
