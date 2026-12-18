"""Разбор таблиц ст. 629 и 630 из sources/nk в nk/fees/tables_prirodnye.json (числа только из текста норм)."""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
ID = re.compile(r'^\d+(\.\d+)*\.$')
NUM = re.compile(r'^(-|\d+(?: \d{3})*(,\d+)?)$')


def num(s):
    return None if s == '-' else float(s.replace(' ', '').replace(',', '.'))


def rows(lines):
    out, cur = [], None
    for l in lines:
        if ID.match(l):
            cur = [l.rstrip('.'), []]; out.append(cur)
        elif cur is not None:
            cur[1].append(l)
    res = []
    for i, body in out:
        vals = []
        while body and NUM.match(body[-1]):
            vals.insert(0, num(body.pop()))
        res.append({'id': i, 'name': ' '.join(body), 'vals': vals})
    return res


def section(text, a, b):
    s = text.index(a); e = text.index(b, s)
    return [x.strip() for x in text[s:e].splitlines() if x.strip()]


t29 = (ROOT / 'sources/nk/st_0629.txt').read_text(encoding='utf-8')
t30 = (ROOT / 'sources/nk/st_0630.txt').read_text(encoding='utf-8')
d = {
    'hunting': rows(section(t29, '2. Ставки платы за пользование животным миром при', 'Примечание.')),
    'fishing': rows(section(t29, '3. Ставки платы за пользование видами животных, являющихся', '4. Ставки платы за пользование видами животных, используемых')),
    'other_animals': rows(section(t29, '4. Ставки платы за пользование видами животных, используемых', 'КОНЕЦ') if 'КОНЕЦ' in t29 else [x.strip() for x in t29[t29.index('4. Ставки платы за пользование видами животных, используемых'):].splitlines() if x.strip()]),
    'wood': rows(section(t30, '2. Ставки платы за пользование лесными и растительными ресурсами за древесину', '3. К ставкам платы')),
}
(ROOT / 'nk/fees/tables_prirodnye.json').write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
for k, v in d.items():
    print(k, len(v), [ (r['id'], len(r['vals'])) for r in v if r['vals'] and len(r['vals'])!=len(v[1]['vals'])][:12])
