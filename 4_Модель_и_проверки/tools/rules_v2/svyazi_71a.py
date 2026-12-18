import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
ARTS = {str(i) for i in range(662, 679)}
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы или раздела в конце текста статьи', '')
    if 'статьей 665' in u or 'статьёй 665' in u: return ('учтено', 'nk/fees/gosposhlina.py court_fee (ст. 665)', '')
    if 'настоящ' in u and 'Кодекса' not in u or 'настоящей главы' in u: return ('учтено', 'nk/fees/gosposhlina.py: связь внутри статьи или главы выражена параметрами функций', '')
n = 0
for r in rows:
    if r['статья'] in ARTS and r['глава'] == 'Глава 71' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание'][:50]) for r in rows if r['статья'] in ARTS and r['глава']=='Глава 71' and not r['статус']][:5])
