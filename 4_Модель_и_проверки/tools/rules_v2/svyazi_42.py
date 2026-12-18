import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'статьей 409' in u: return ('учтено', 'nk/ipn/self_declared.py (срок и порядок декларации ст. 409); nk/ipn/asset_declaration.py authority_fallback_date', '')
    if 'статьей 117' in u: return ('вне волны', 'ст. 117 (дополнительная налоговая отчётность): пункт 9.2 исполнителя 1; nk/ipn/asset_declaration.py repeat_allowed (art117_additional входом)', 'на расчёт не влияет')
    if 'статьи 423' in u or 'статье 423' in u or 'статьи 422' in u or 'статьей 424' in u: return ('учтено', 'nk/ipn/asset_declaration.py: переход между статьями главы 42 выражен функциями', '')
    if 'настоящ' in u: return ('учтено', 'nk/ipn/asset_declaration.py: связь внутри статьи выражена параметрами функций', '')
n = 0
for r in rows:
    if r['глава'] == 'Глава 42' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание']) for r in rows if r['глава']=='Глава 42' and not r['статус']])
