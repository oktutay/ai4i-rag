"""eval/raw/*.txt -> data/eval_questions.json

Line formats (fields separated by |, '#' starts a comment):
  s|pdf_page|question|A|B|C|D|ANSWER            one answer
  m|pdf_page|question|A|B|C|D|AB                several answers (letters concatenated)
  t|pdf_page|statement|D or S                   true/false (Đúng / Sai)
  c|pdf_page|question|A|B|C|D|ANSWER|note       calculation (same as s, tagged)
"""
import json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
KIND = {'s': 'single', 'm': 'multi', 't': 'truefalse', 'c': 'single'}
out = []
for f in sorted((ROOT / 'eval' / 'raw').glob('*.txt')):
    for n, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'): continue
        p = [x.strip() for x in line.split('|')]
        tag, pdf = p[0], int(p[1])
        if tag == 't':
            assert len(p) == 4 and p[3] in 'DS', (f.name, n)
            options = {'A': 'Đúng', 'B': 'Sai'}; ans = ['A' if p[3] == 'D' else 'B']
        else:
            assert len(p) >= 8, (f.name, n, len(p))
            options = dict(zip('ABCD', p[3:7])); ans = sorted(p[7])
            assert set(ans) <= set(options) and (tag != 'm' or len(ans) > 1), (f.name, n)
            assert tag == 'm' or len(ans) == 1, (f.name, n)
        if tag != 't':  # authored with the right answer first; shuffle so position carries no signal
            rng = random.Random(f'{f.stem}-{n}')
            order = list(options.items()); rng.shuffle(order)
            remap = {old: new for new, (old, _) in zip('ABCD', order)}
            options = {new: text for new, (_, text) in zip('ABCD', order)}
            ans = sorted(remap[a] for a in ans)
        out.append({'id': len(out) + 1, 'kind': KIND[tag], 'calc': tag == 'c', 'question': p[2],
                    'options': options, 'answer': ans, 'pdf_page': pdf, 'book_page': pdf - 15,
                    'source': f.stem})
(ROOT / 'data' / 'eval_questions.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
from collections import Counter
print(len(out), Counter(q['kind'] for q in out), Counter(q['source'] for q in out))
