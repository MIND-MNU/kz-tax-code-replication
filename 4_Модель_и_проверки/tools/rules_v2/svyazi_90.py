import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'статьи 791' in u: return ('учтено', 'nk/subsoil/royalty.py is_payer', '')
    if 'статьи 780' in u: return ('учтено', 'nk/subsoil/ndpi_min.py exchange_price; nk/subsoil/royalty.py product_value', '')
    if 'статьи 256' in u: return ('учтено', 'nk/subsoil/royalty.py correction_period; ст. 256 п. 2: корректировка доходов в периоде наступления случая (nk/kpn/income.py)', '')
    if 'настоящ' in u: return ('учтено', 'nk/subsoil/royalty.py: связь внутри статьи или главы выражена параметрами функций', '')
n = 0
for r in rows:
    if r['глава'] == 'Глава 90' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n)
