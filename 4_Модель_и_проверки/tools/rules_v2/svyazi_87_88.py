import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
CH = {'Глава 87', 'Глава 88'}
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if '776' in u: return ('вне волны', 'ст. 776 (глава 89, пункт 8.8в): котировка нефти входом price; nk/subsoil/bonus.py reserves_value', 'после 8.8в уточнить')
    if '780' in u: return ('вне волны', 'ст. 780 (глава 89, пункт 8.8в): котировки ТПИ входом; nk/subsoil/bonus.py reserves_value', 'после 8.8в уточнить')
    if 'настоящ' in u: return ('учтено', 'nk/subsoil/bonus.py, nk/subsoil/historic.py: связь внутри статьи выражена параметрами функций', '')
    return None
n = 0
for r in rows:
    if r['глава'] in CH and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание']) for r in rows if r['глава'] in CH and not r['статус']])
