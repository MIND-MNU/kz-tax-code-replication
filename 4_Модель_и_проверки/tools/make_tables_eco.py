"""Разбор таблиц ставок ст. 639 из sources/nk в nk/fees/tables_eco.json (плата за негативное воздействие на окружающую среду)."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_tables_prirodnye import rows, ROOT

t = [x.strip() for x in (ROOT / 'sources/nk/st_0639.txt').read_text(encoding='utf-8').splitlines() if x.strip()]
# границы: начало каждого пункта «N. Ставки» и подпунктов «1) с 1 января», «2) с 1 января» внутри пунктов 3, 8, 11
marks = []
cur_p = None
for i, l in enumerate(t):
    m = re.match(r'^(\d+)\. Ставки платы', l)
    if m:
        cur_p = int(m.group(1)); marks.append((f'p{cur_p}', i))
    m = re.match(r'^([12])\) с 1 января (\d{4}) года', l)
    if m and cur_p in (3, 8, 11):
        marks.append((f'p{cur_p}_{m.group(1)}', i))
marks.append(('end', len(t)))
out = {}
for (k, a), (_, b) in zip(marks, marks[1:]):
    if k == 'p13':
        continue
    chunk = t[a + 1:b]
    if k in ('p3', 'p8', 'p11'):
        continue
    out[k] = rows(chunk)
(ROOT / 'nk/fees/tables_eco.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
for k, v in out.items():
    print(k, len(v), sorted({len(r['vals']) for r in v}))
