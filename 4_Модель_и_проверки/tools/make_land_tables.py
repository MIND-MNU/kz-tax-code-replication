"""Разбор таблиц ставок земельного налога (НК ст. 576, 577, 578) из sources/nk в nk/land/tables.json. Ставки не набираются вручную."""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def num(s): return float(s.replace(' ', '').replace(' ', '').replace(',', '.'))
def lines(n): return [l.strip() for l in (ROOT / f'sources/nk/st_{n}.txt').read_text(encoding='utf-8').splitlines()]
def bonitet(n, cols_per_row, headline_marker):
    ls = lines(n)
    tables, cur, started = [], None, False
    i = 0
    while i < len(ls):
        l = ls[i]
        if l.startswith('Базовая налоговая ставка (теңге)') and cols_per_row == 3:
            cur = {}; tables.append(cur); i += 1
            while ls[i] in ('1', '2', '3'): i += 1
            continue
        if cur is not None and cols_per_row == 3 and re.fullmatch(r'\d+\.', l):
            ball = ls[i + 1]; rate = ls[i + 2]
            cur['over100' if ball.startswith('свыше') else int(ball)] = num(rate); i += 3; continue
        i += 1
    return tables
def bonitet578():
    ls = lines('0578'); out = {}
    i = next(k for k, l in enumerate(ls) if l == '6') + 1
    while i + 5 < len(ls) and re.fullmatch(r'\d+\.', ls[i]):
        for j in (0, 3):
            ball, rate = ls[i + j + 1], ls[i + j + 2]
            out['over100' if ball.startswith('свыше') else int(ball)] = num(rate)
        i += 6
    return out
def settlements():
    ls = lines('0577'); rows = {}
    i = 0
    while i < len(ls):
        if re.fullmatch(r'\d+\.', ls[i]):
            k = int(ls[i][:-1]); name = ls[i + 1]
            if k <= 20 or k in (22, 23, 25, 26, 29, 30):
                rows[k] = (name, num(ls[i + 2]), num(ls[i + 3])); i += 4; continue
        i += 1
    return rows
if __name__ == '__main__':
    t = bonitet('0576', 3, '')
    s = settlements()
    out = {'steppe': t[0], 'desert': t[1], 'industry': bonitet578(),
           'settlements': {str(k): {'name': v[0], 'non_housing': v[1], 'housing': v[2]} for k, v in s.items()}}
    (ROOT / 'nk/land/tables.json').write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding='utf-8')
    print({k: len(v) for k, v in out.items()})
