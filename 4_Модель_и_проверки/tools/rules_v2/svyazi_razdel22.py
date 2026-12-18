import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
ARTS = {str(i) for i in range(828, 849)}
def rule(r):
    u, a = r['упоминание'], r['статья']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'Кодекса Республики Казахстан от 25 декабря 2017' in u or 'Республ' in u and '2017' in u: return ('другой акт', 'прежний Налоговый кодекс от 25.12.2017 (утратил силу с 1.1.2026, ст. 848 п. 3): в sources не нужен, переходная норма закодирована в nk/transition.py', '')
    if a == '848':
        if '1-1 статьи 68' in u: return ('учтено', 'nk/transition.py old_code_provision_in_force (прежний кодекс, п. 1-1 ст. 68)', '')
        if re.search(r'статьи 189|статьи 92', u): return ('учтено', 'nk/transition.py code_in_force (ст. 189 с 1.7.2026, ст. 92 с 1.1.2027)', '')
        return ('учтено', 'nk/core/sunset.py SUNSET; nk/transition.py norm_in_force (ст. 848 п. 2)', '')
    if 'статьи 773' in u or u.strip() == 'Статья 773': return ('учтено', 'nk/subsoil/ndpi_hc.py is_payer (приостановка по ст. 845)', '')
    if 'статьи 746' in u: return ('учтено', 'nk/subsoil/rent_export.py is_payer, suspension_active (приостановка по ст. 835)', '')
    if re.search(r'статьи (382|383)|статьи 391', u): return ('учтено', 'nk/transition.py housing_exempt, land_exempt, ddu_assignment_exempt, real_estate_gain_taxable, ddu_gain_taxable; основные нормы: nk/ipn/gains.py', '')
    if 'главой 49' in u: return ('учтено', 'nk/nds/credit.py; nk/transition.py vat_credit_car', '')
    if 'статьей 723' in u or 'статье 720' in u or 'статьи 720' in u or '720' in u: return ('учтено', 'nk/regimes (спецрежимы, глава 78-79); nk/transition.py snr_transition', '')
    if 'статьи 615' in u: return ('вне волны', 'ст. 615 п. 4 (сбор за регистрацию ТС): пункт 8.2 исполнителя 2; nk/transition.py n3_registration_fee_applies', '')
    if 'статьи 645' in u: return ('вне волны', 'ст. 645 п. 2 (плата за радиочастотный спектр): пункт 8.2 исполнителя 2; nk/transition.py radio_spectrum_reduction', '')
    if 'статьей 122' in u: return ('вне волны', 'ст. 122 (зачёт излишне уплаченной суммы): пункт 9.2 исполнителя 1; nk/transition.py ipn_refund_amount (offset_debt)', '')
    if 'главой 12' in u: return ('вне волны', 'глава 12 (камеральный контроль, уведомления): пункт 9.4 исполнителя 1', 'на сумму не влияет')
    if 'настоящ' in u: return ('учтено', 'nk/transition.py: связь внутри статьи выражена параметрами функций', '')
n = 0
for r in rows:
    if r['статья'] in ARTS and r['глава'] == 'Глава 95' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание'][:50]) for r in rows if r['статья'] in ARTS and r['глава']=='Глава 95' and not r['статус']])
