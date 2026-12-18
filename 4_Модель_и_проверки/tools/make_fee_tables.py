"""Разбор таблиц ставок сборов из sources/nk/st_0615.txt, st_0616.txt в nk/fees/tables.json (ставки не набираются вручную)."""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
ID = re.compile(r'^\d+(?:\.\d+)*\.$')
def num(s): return float(s.replace(' ', '').replace(' ', '').replace(',', '.'))
def lines(n): return [l.strip() for l in (ROOT / f'sources/nk/st_{n}.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
def table(ls):
    out, cur = {}, None
    for l in ls:
        if ID.match(l):
            cur = l.rstrip('.'); out[cur] = []
        elif cur is not None:
            out[cur].append(l)
    res = {}
    for k, v in out.items():
        txt = ' '.join(v)
        m = re.search(r'(?:\|\s*|\s)(\d+(?:[  ]\d{3})*(?:,\d+)?)\s*$', txt)
        if re.search(r'%\s+от ставки', txt):
            res[k] = {'name': txt, 'rule': 'percent'}
        elif m and not txt.rstrip().endswith(':'):
            res[k] = {'name': txt[:m.start()].strip(' |'), 'mrp': num(m.group(1))}
    return res
def section(ls, start_pat, end_pat):
    a = next(i for i, l in enumerate(ls) if re.match(start_pat, l))
    b = next((i for i, l in enumerate(ls) if i > a and re.match(end_pat, l)), len(ls))
    return ls[a + 1:b]
if __name__ == '__main__':
    l615 = lines('0615'); l616 = lines('0616')
    r = {
        'reg_legal': table(section(l615, r'^2\. Ставки сбора за государственную', r'^3\. Ставки')),
        'reg_transport': table(section(l615, r'^3\. Ставки сбора за государственную', r'^\Z')),
        'license_activities': table(section(l616, r'^4\. Ставки лицензионного', r'^5\. Ставки')),
        'license_hydrocarbon': table(section(l616, r'^5\. Ставки лицензионного', r'^6\. Ставки')),
    }
    (ROOT / 'nk/fees/tables.json').write_text(json.dumps(r, ensure_ascii=False, indent=0), encoding='utf-8')
    print({k: len(v) for k, v in r.items()})
