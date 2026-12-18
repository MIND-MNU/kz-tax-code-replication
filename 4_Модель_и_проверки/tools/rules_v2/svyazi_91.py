import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
def rule(r):
    u, a = r['упоминание'], r['статья']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'статьи 761' in u: return ('битая', 'ст. 761 (подписной бонус) не содержит предельных сумм распределения чистого дохода; смысл по ст. 807 п. 2 пп. 2): nk/subsoil/excess_profit.py distribute', 'Н2-4-25')
    if 'пункте 1 статьи 755' in u: return ('учтено', 'nk/subsoil/excess_profit.py is_payer (contract_art755_stable)', '')
    if 'статьей 337' in u: return ('учтено', 'nk/kpn/reduction_337.py (доходы и расходы ст. 337); nk/subsoil/excess_profit.py taxable_income (art337_adjustment)', '')
    if re.search(r'статьями 244|статьями 257|статьями 303|статьях 250|статьями 250', u): return ('учтено', 'nk/kpn/income_items.py, nk/kpn/deduct_general.py, nk/kpn/fixed_assets.py; nk/subsoil/excess_profit.py gross_income, deductions', 'часть статей в главах 27-31 (исполнитель 3)')
    if 'пунктом 1 статьи 357' in u or 'подпунктом 4) пункта 1 статьи 357' in u: return ('учтено', 'nk/kpn/rates.py (RATE_OTHER, RATE_NONRESIDENT_PE); nk/subsoil/excess_profit.py KPN_RATE, PE_RATE', '')
    if 'статьей 345' in u: return ('учтено', 'nk/kpn/core.py (налогооблагаемый доход); nk/subsoil/excess_profit.py kpn_on_contract', '')
    if 'статьями 338' in u: return ('учтено', 'nk/kpn/losses.py (перенос убытков); nk/subsoil/excess_profit.py kpn_on_contract (loss_carry)', '')
    if 'статьей 689' in u: return ('вне волны', 'ст. 689 (раздел 15, пункт 8.5, исполнитель 3): nk/nonres/pe_tax.py; в nk/subsoil/excess_profit.py pe_net_income_tax объект входом', '')
    if re.search(r'статьей 80[2-9]|статьей 799|статьей 801|статьей 802|статьей 804|статьей 805|статьей 806|статьей 808|статьи 808', u): return ('учтено', 'nk/subsoil/excess_profit.py: переход между статьями главы выражен цепочкой функций', '')
    if 'настоящ' in u: return ('учтено', 'nk/subsoil/excess_profit.py: связь внутри статьи или главы выражена параметрами функций', '')
n = 0
for r in rows:
    if r['глава'] == 'Глава 91' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание']) for r in rows if r['глава']=='Глава 91' and not r['статус']])
