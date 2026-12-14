"""Build report/Slide.pdf from slides.html and report/BaoCao.pdf from BaoCao.md (headless Chrome)."""
import re, subprocess, tempfile
from pathlib import Path

import pypandoc

HERE = Path(__file__).resolve().parent
FONTS = (HERE.parent / "app" / "static" / "fonts").as_uri()


def chrome(source: Path, target: Path):
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", f"--user-data-dir={profile}",
                        "--no-pdf-header-footer", "--allow-file-access-from-files",
                        f"--print-to-pdf={target}", source.as_uri()], check=True, capture_output=True, timeout=120)


chrome(HERE / "slides.html", HERE / "Slide.pdf")

# The written report; the team line is left out while it is still a placeholder.
markdown = re.sub(r'^author: ".*\[điền.*\n', "", (HERE / "BaoCao.md").read_text("utf-8"), flags=re.M)
css = f"""<style>
@font-face{{font-family:BVP;src:url({FONTS}/BeVietnamPro-Regular.ttf)}}
@font-face{{font-family:BVP;font-weight:bold;src:url({FONTS}/BeVietnamPro-SemiBold.ttf)}}
@page{{size:A4;margin:18mm}} body{{font:10.5pt/1.55 BVP,sans-serif;max-width:none;margin:0;padding:0}}
h1{{font-size:14pt;margin-top:1.4em}} h2{{font-size:11.5pt}} h1.title{{font-size:17pt}} header{{margin-bottom:1em}}
table{{border-collapse:collapse;width:100%;margin:.8em 0;font-size:9.5pt}} th,td{{border:1px solid #bbb;padding:4px 7px;text-align:left}}
pre{{background:#f5f5f0;padding:10px;font-size:8.8pt;white-space:pre-wrap}} h1,h2{{break-after:avoid}} tr{{break-inside:avoid}}
</style>"""
with tempfile.TemporaryDirectory() as work:
    page = Path(work) / "report.html"
    body = pypandoc.convert_text(markdown, "html", format="markdown", extra_args=["--standalone"])
    page.write_text(body.replace("</head>", css + "</head>"), "utf-8")
    chrome(page, HERE / "BaoCao.pdf")
print("ok")
