import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующего раздела или главы в конце текста статьи', '')
    if 'статье 755' in u or 'статьей 755' in u: return ('учтено', 'nk/subsoil/general.py tax_law_year; nk/subsoil/in_kind.py royalty_in_kind_allowed', '')
    if 'статьи 748' in u or 'пунктом 2 статьи 748' in u: return ('учтено', 'nk/subsoil/rent_export.py in_kind_allowed', '')
    if 'настоящ' in u: return ('учтено', 'nk/subsoil/in_kind.py: связь внутри статьи выражена параметрами функций', '')
n = 0
for r in rows:
    if r['глава'] == 'Глава 93' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание']) for r in rows if r['глава']=='Глава 93' and not r['статус']])
