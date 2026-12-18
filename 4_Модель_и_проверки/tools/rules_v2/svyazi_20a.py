import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
ARTS = {'202', '203', '204', '205', '206', '207', '208', '209', '210', '211', '212', '213', '214', '215', '216', '217'}
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'статьей 215' in u: return ('учтено', 'nk/admin/joint.py joint_allocation (совместная деятельность, ст. 215)', '')
    if 'подпунктом 2) пункта 3 статьи 755' in u: return ('учтено', 'nk/subsoil/general.py consortium_share (способ 2: оператор сводно); nk/admin/joint.py consortium_forms_filed_by', '')
    if re.search(r'статьи 216|статьей 216', u): return ('вне волны', 'ст. 216 (сводный налоговый учёт, пункт 9.5б): будет закодирована в этом же пункте; nk/subsoil/general.py consortium_share', 'после 9.5б уточнить')
    if 'главой 21' in u: return ('учтено', 'nk/admin/ip_accounting.py (глава 21)', '')
    if 'статьи 280' in u: return ('вне волны', 'ст. 280 п. 2 (нормы амортизации, глава 29): пункт 8.6 исполнителя 3', '')
    if 'статьей 755' in u or 'пунктом 3 статьи 755' in u: return ('учтено', 'nk/subsoil/general.py consortium_share (ст. 755 п. 3)', '')
    if 'статьи 487' in u or 'статьи 312' in u: 
        return ('учтено', 'nk/nds/credit_methods.py (ст. 487 п. 2 пп. 5)); nk/admin/tax_accounting.py policy_min_term_years', '') if '487' in u else ('вне волны', 'ст. 312 (глава 29, пункт 8.6 исполнителя 3)', '')
    if 'статьей 237' in u: return ('учтено', 'nk/kpn (курсовая разница ст. 237 п. 4); nk/admin/tax_accounting.py fx_adjustment_treatment', '')
    if 'пунктом 8 статьи 56' in u: return ('учтено', 'nk/admin/documents.py (учёт денег и имущества от иностранных источников, ст. 56 п. 8)', '')
    if 'статьи 202' in u or 'статьёй 202' in u: return ('учтено', 'nk/admin/tax_accounting.py accounting_documents (ст. 202)', '')
    if 'пункта 2 статьи 320' in u or 'пунктами 8' in u or 'статьи 320' in u: return ('вне волны', 'ст. 320 п. 2 пп. 8)-10) (глава 30, пункт 8.6е исполнителя 3): регистр уменьшений требований к должникам', '')
    if 'статьей 65' in u: return ('учтено', 'nk/admin/obligation.py limitation_years; nk/admin/tax_accounting.py retention_end', '')
    if 'статьями 303' in u: return ('вне волны', 'ст. 303-313 (глава 29, пункты 8.6в, 8.6г исполнителя 3): группы активов недропользователей; nk/admin/tax_accounting.py retention_end', '')
    if 'разделом 17' in u: return ('учтено', 'nk/prefs, nk/subsoil (преференции раздела 17); nk/admin/tax_accounting.py retention_end (preference)', '')
    if 'статьей 757' in u: return ('учтено', 'nk/subsoil/accounting.py (раздельный учёт недропользователей, ст. 757)', '')
    if 'статьей 490' in u: return ('учтено', 'nk/nds/credit_methods.py (деятельность ст. 490: зачёт НДС)', '')
    if 'статьи 307' in u: return ('вне волны', 'ст. 307 (глава 29, пункт 8.6г исполнителя 3): группы активов и перенос убытков категории; nk/subsoil/accounting.py kpn_taxable_total', '')
    if 'статьей 263' in u: return ('учтено', 'nk/kpn/deduct_interest.py (вычет по вознаграждениям, ст. 263)', '')
    if 'пункта 2 статьи 337' in u: return ('учтено', 'nk/kpn/reduction_337.py (уменьшение КПН по лизингу, ст. 337 п. 2 пп. 1)); nk/admin/leasing.py qualifies', '')
    if 'статьей 504' in u: return ('учтено', 'nk/nds/payment.py (налоговый период по НДС, ст. 504); nk/admin/leasing.py secondary_leasing_ok (same_tax_period)', '')
    if 'главой 50' in u: return ('учтено', 'nk/nds/invoice.py (счета-фактуры плательщиков, глава 50)', '')
    if 'статьями 208 и 209' in u: return ('учтено', 'nk/admin/np_invoice.py (неплательщики)', '')
    if 'статьей 495' in u or 'статьей 494' in u or 'статьями 494' in u: return ('учтено', 'nk/nds/invoice.py (комиссионер, экспедитор, ст. 494-498)', '')
    if 'статьей 477' in u: return ('учтено', 'nk/nds/exempt_list.py (финансовые операции ст. 477); nk/admin/np_invoice.py EXEMPT_PAYMENT_KINDS_2', '')
    if 'пункте 1 статьи 131' in u: return ('вне волны', 'ст. 131 п. 1 (глава 10, пункт 9.3г исполнителя 1; покупатели - органы и лица с зачётом и возвратом): nk/admin/np_invoice.py invoice_required (buyer_art_131_p1)', '')
    if 'статьей 88' in u: return ('учтено', 'nk/admin/measures.py (приостановление операций, ст. 88); nk/admin/np_invoice.py paper_entry_deadline', '')
    if 'статьи 460' in u or 'статьей 493' in u: return ('учтено', 'nk/nds/turnover.py (ст. 460); nk/nds/invoice.py invoice_deadline (ст. 493)', '')
    if 'статьей 93' in u: return ('учтено', 'nk/admin/registration.py (риски, ст. 93); nk/admin/np_invoice.py authenticated_by (biometric_risk)', '')
    if 'настоящ' in u: return ('учтено', 'nk/admin/tax_accounting.py, nk/admin/np_invoice.py: связь внутри статьи выражена параметрами функций', '')
n = 0
for r in rows:
    if r['статья'] in ARTS and r['глава'] == 'Глава 20' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание'][:50]) for r in rows if r['статья'] in ARTS and r['глава']=='Глава 20' and not r['статус']])
