import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'главами 88' in u: return ('учтено', 'nk/subsoil/historic.py, ndpi_hc.py, excess_profit.py (порядок без АНН)', '')
    if 'статьями 256 и 288' in u: return ('учтено', 'nk/subsoil/ant.py tax_base (art256_288_adj); ст. 256: nk/kpn/income.py; ст. 288 (глава 28, исполнитель 3, пункт 8.6)', 'поправка входом')
    if 'пунктом 4 статьи 756' in u: return ('учтено', 'nk/subsoil/general.py complex_window; nk/subsoil/ant.py rate (complex_marine), carry_forward', '')
    if 'статьей 255' in u: return ('учтено', 'nk/kpn/income.py (уменьшение СГД ст. 255); nk/subsoil/ant.py tax_base (art255_reduction)', '')
    if 'статье 263' in u: return ('учтено', 'nk/kpn/deduct_interest.py; nk/subsoil/ant.py tax_base (interest_in_deductions)', '')
    if 'статьями 303' in u: return ('учтено', 'nk/kpn/fixed_assets.py; nk/subsoil/ant.py tax_base (fx_loss_excess_in_deductions)', '')
    if 'статьей 814' in u: return ('учтено', 'nk/subsoil/ant.py rate', '')
    if 'статьи 776' in u: return ('учтено', 'nk/subsoil/ndpi_hc.py world_price', '')
    if 'настоящ' in u: return ('учтено', 'nk/subsoil/ant.py: связь внутри статьи выражена параметрами функций', '')
n = 0
for r in rows:
    if r['глава'] == 'Глава 92' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание']) for r in rows if r['глава']=='Глава 92' and not r['статус']])
