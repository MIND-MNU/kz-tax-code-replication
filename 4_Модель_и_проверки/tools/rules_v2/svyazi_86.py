import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
CH = {'Глава 86'}
def rule(r):
    u, a = r['упоминание'], r['статья']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    ext = 'Кодекса' in u or re.search(r'статьи \d+|статье \d+|статьей \d+|статьями', u)
    if re.search(r'(настоящ\w+ (пункт|стать|глав)\w*|части \w+ настоящего пункта)', u) and not ('статьи 757' in u):
        w = 'nk/subsoil/accounting.py' if a in ('757', '758') else 'nk/subsoil/general.py'
        return ('учтено', f'{w}: связь внутри статьи выражена параметрами функций', '')
    if 'статьи 757' in u: return ('учтено', 'nk/subsoil/accounting.py allocate, METHODS, reissue_method', '')
    if 'пункте 4 настоящей' in u or 'пункте 5 настоящей' in u or 'пункте 6 настоящей' in u: return ('учтено', 'nk/subsoil/accounting.py', '')
    if re.search(r'статьи 755|статьёй 755|пункте 1 статьи 755|пунктом 1 статьи 755', u) or 'статьи 755' in u: return ('учтено', 'nk/subsoil/general.py tax_law_year, cancelled_tax_continues', '')
    if '688' in u: return ('вне волны', 'ст. 688-691 (раздел 15, пункт 8.5, исполнитель 3); nk/subsoil/general.py nonresident_extra', '')
    if 'главой 9' in u: return ('вне волны', 'глава 9 (налоговые формы, пункт 9.3 исполнителя 1): форма отчётности суммы не меняет', 'не влияет на расчёт')
    if re.search(r'статьи (305|277)|пункта 5 статьи (305|277)', u): return ('вне волны', 'главы 27-31 (КПН недропользователей), пункт 8.6 исполнителя 3; nk/subsoil/general.py COMPLEX_PROVISIONS', '')
    if re.search(r'статье 305', u): return ('вне волны', 'ст. 305 (пункт 8.6 исполнителя 3): группа амортизируемых активов недропользователя; nk/subsoil/accounting.py reissue_split', '')
    if 'статьи 813' in u: return ('вне волны', 'ст. 813 (раздел 22, пункт 9.7, исполнитель 4); nk/subsoil/general.py COMPLEX_PROVISIONS', '')
    if 'статьи 743' in u or 'статьей 743' in u: return ('учтено', 'nk/prefs/invest.py gas_onshore_kpn; nk/subsoil/general.py COMPLEX_PROVISIONS', '')
    if '781' in u: return ('вне волны', 'ст. 781 (глава 89, пункт 8.8): строка 13 таблицы ставок НДПИ; nk/subsoil/accounting.py EXEMPT_CONTRACT_KINDS', '')
    if 'статьи 216' in u or 'статьёй 216' in u or '216' in u: return ('вне волны', 'ст. 216 (пункт 9.2 исполнителя 1): сводный учёт участников консорциума; nk/subsoil/general.py consortium_share', '')
    if '339' in u: return ('учтено', 'nk/kpn/losses.py (перенос убытков)', '')
    if '263' in u: return ('учтено', 'nk/kpn/deduct_interest.py (вычет по вознаграждениям)', '')
    if '239' in u: return ('учтено', 'nk/kpn/income_items.py (доход от реализации по ст. 239); nk/subsoil/accounting.py contract_income_from_sale', '')
    return None
n = 0
for r in rows:
    if r['глава'] in CH and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание']) for r in rows if r['глава'] in CH and not r['статус']])
