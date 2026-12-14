import sys
from pathlib import Path
for a in sys.argv[1:]:
    n=int(a); t=' '.join(Path(f'data/ocr_tesseract/p{n:03d}.txt').read_text(encoding='utf-8').split())
    print(f'### pdf{n} (sách tr.{n-15})\n{t}\n')
