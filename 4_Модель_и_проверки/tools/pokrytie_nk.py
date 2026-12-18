"""Г4-46: таблица покрытия тестами nk/ по ВСЕМ пакетам и модулям верхнего уровня из cov.json (pytest --cov=nk --cov-report=json:ПУТЬ).
Запуск: python3 tools/pokrytie_nk.py ПУТЬ_cov.json. Пишет docs/v4/pokrytie_nk_files.csv (покрытие по файлам) и docs/v4/pokrytie_nk_pakety.csv
(по пакетам; сумма строк равна итогу). Отчёт docs/v4/pokrytie_nk.md правится вручную по этим двум файлам."""
import csv
import json
import sys
from collections import OrderedDict

d = json.load(open(sys.argv[1]))
files = d['files']
rows = []
for f, v in sorted(files.items()):
    s = v['summary']
    rows.append((f, s['num_statements'], s['covered_lines'], s['missing_lines']))
with open('docs/v4/pokrytie_nk_files.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['файл', 'строк', 'покрыто', 'не покрыто', 'доля'])
    for f, n, c, m in rows:
        w.writerow([f, n, c, m, f'{c / n:.3f}' if n else ''])
pk = OrderedDict()
for f, n, c, m in rows:
    parts = f.split('/')
    key = 'nk/' + parts[1] if len(parts) > 2 else 'nk/(верхний уровень)'
    a = pk.setdefault(key, [0, 0, 0])
    a[0] += n; a[1] += c; a[2] += 1
with open('docs/v4/pokrytie_nk_pakety.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['пакет', 'файлов', 'строк', 'покрыто', 'доля'])
    for k, (n, c, nf) in sorted(pk.items(), key=lambda kv: -kv[1][1] / max(kv[1][0], 1)):
        w.writerow([k, nf, n, c, f'{c / n:.3f}' if n else ''])
    tn = sum(a[0] for a in pk.values()); tc = sum(a[1] for a in pk.values())
    w.writerow(['ИТОГО', len(rows), tn, tc, f'{tc / tn:.3f}'])
print('итого', tn, tc, f'{tc / tn:.4f}', 'файлов', len(rows), 'нулевых', sum(1 for r in rows if r[1] and r[2] == 0))
