"""Проставить статус в docs/v3/sertifikaty_spisok.csv: python3 scripts/sert_status.py 'Н2.3-29,Н2.3-30' 'текст статуса'"""
import csv, sys
p = 'docs/v3/sertifikaty_spisok.csv'
rows = list(csv.reader(open(p, encoding='utf-8')))
ids = set(sys.argv[1].split(','))
n = 0
for r in rows[1:]:
    if r[1] in ids:
        r[5] = sys.argv[2]; n += 1
assert n == len(ids), (n, ids)
csv.writer(open(p, 'w', encoding='utf-8', newline='')).writerows(rows)
