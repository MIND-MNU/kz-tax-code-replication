import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
CH = {'Глава 89'}
def rule(r):
    u, a = r['упоминание'], r['статья']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'главой 93' in u: return ('вне волны', 'глава 93 (пункт 8.8д, исполнитель 4): порядок натуральной уплаты; nk/subsoil/ndpi_hc.py in_kind_allowed, split_volume (in_kind)', 'после 8.8д уточнить')
    if 'статьи 791' in u: return ('вне волны', 'ст. 791 п. 1 (глава 90, пункт 8.8г): роялти; nk/subsoil/ndpi_hc.py is_payer (royalty_paid)', 'после 8.8г уточнить')
    if 'статьи 773' in u: return ('учтено', 'nk/subsoil/ndpi_hc.py is_payer (приостановка по ст. 845)', '')
    if 'пункте 1 статьи 755' in u: return ('учтено', 'nk/subsoil/general.py tax_law_year', '')
    if 'пункта 4 статьи 753' in u: return ('учтено', 'nk/subsoil/ndpi_min.py low_profit_option; nk/subsoil/general.py (753 п. 4)', '')
    if re.search(r'статьи 774|статье 774', u): return ('учтено', 'nk/subsoil/ndpi_hc.py split_volume, value_of_parts', '')
    if re.search(r'статьи 776|статьей 776|ст. 776', u): return ('учтено', 'nk/subsoil/ndpi_hc.py world_price, value_of_parts', '')
    if re.search(r'статье 778|статьей 778', u): return ('учтено', 'nk/subsoil/ndpi_hc.py oil_rate_2026, oil_rate_2027, plan_rate_adjustment', '')
    if re.search(r'статьи 780|статьей 780', u): return ('учтено', 'nk/subsoil/ndpi_min.py value, weighted_sale_price', '')
    if re.search(r'статьей 781|статьи 782', u): return ('учтено', 'nk/subsoil/ndpi_min.py rate, uranium_rate, zero_rate_60_months', '')
    if re.search(r'статьи 786', u): return ('учтено', 'nk/subsoil/ndpi_min.py technogenic_unextracted_tax, COMMON_MRP', '')
    if 'настоящ' in u:
        w = 'nk/subsoil/ndpi_hc.py' if a in ('772', '773', '774', '775', '776', '777', '778') else 'nk/subsoil/ndpi_min.py'
        return ('учтено', f'{w}: связь внутри статьи или главы выражена параметрами функций', '')
    return None
n = 0
for r in rows:
    if r['глава'] in CH and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание']) for r in rows if r['глава'] in CH and not r['статус']])
