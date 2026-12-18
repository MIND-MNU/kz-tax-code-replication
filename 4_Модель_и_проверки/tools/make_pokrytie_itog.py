"""Сводная таблица покрытия по главам: reports/pokrytie_itog.md (статусы docs/pokrytie.csv, svyazi.csv, instituty.csv)."""
import csv
import collections
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(ROOT / 'docs/pokrytie.csv', encoding='utf-8')))
done = [l.strip() for l in open(ROOT / 'docs/pokrytie_gotovo.txt', encoding='utf-8') if l.strip()]


def chap_key(c):
    m = re.search(r'\d+', c)
    return (0, int(m.group())) if m else (1, c)


by = collections.defaultdict(collections.Counter)
for r in rows:
    by[r['глава']][r['статус'] or 'нет статуса'] += 1
st = ['код', 'определение', 'процедура', 'отсылка', 'вне модели', 'нет статуса']
out = ['# Покрытие норм первой волны', '',
       'Источник: `docs/pokrytie.csv` (строка = пункт или подпункт нормы). Глава «закрыта», если указана в `docs/pokrytie_gotovo.txt`: у всех её строк, связей и понятий есть статус. Таблица строится `tools/make_pokrytie_itog.py`.', '',
       '| Глава | Закрыта | Всего | ' + ' | '.join(st) + ' |', '|---|---|---|' + '---|' * len(st)]
tot = collections.Counter()
for c in sorted(by, key=chap_key):
    cnt = by[c]
    n = sum(cnt.values())
    tot.update(cnt)
    out.append(f"| {c} | {'да' if c in done else 'нет'} | {n} | " + ' | '.join(str(cnt.get(s, 0)) for s in st) + ' |')
n = sum(tot.values())
out.append(f"| **Итого** | | {n} | " + ' | '.join(str(tot.get(s, 0)) for s in st) + ' |')
cl = sum(sum(by[c].values()) for c in by if c in done)
out += ['', f'Закрытые главы: {len([c for c in by if c in done])} из {len(by)}; строк в закрытых главах {cl} из {n} ({100 * cl / n:.1f}%).', '',
        'Строки «вне модели» относятся к недропользованию, нерезидентам, СЭЗ, инвестконтрактам и имущественным налогам (CLAUDE.md).', '']
for f, title in (('svyazi.csv', 'Связи (отсылки между нормами)'), ('instituty.csv', 'Понятия')):
    r2 = list(csv.DictReader(open(ROOT / 'docs' / f, encoding='utf-8')))
    c = collections.Counter((x['статус'] or 'нет статуса') for x in r2)
    out.append(f'**{title}:** всего {len(r2)}; ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items(), key=lambda x: -x[1])))
    out.append('')
(ROOT / 'reports/pokrytie_itog.md').write_text('\n'.join(out), encoding='utf-8')
