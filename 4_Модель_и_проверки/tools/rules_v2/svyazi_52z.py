"""Связи главы 52 (ст. 511-526): после разбора остатка пункта 8.4а."""
import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
V = 'nk/eaeu/vat.py, nk/eaeu/vat_docs.py'
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'статьи 447' in u: return ('учтено', 'nk/nds/payers.py (плательщики НДС, ст. 447)', '')
    if re.search(r'статьями 448|статьями 461|статьи 459|статье 459|статьей 459|пунктом 1 статьи 459', u): return ('учтено', 'nk/nds/turnover.py (объекты, облагаемый оборот, дата, размер, ст. 448, 449, 454, 459, 461-463)', '')
    if re.search(r'статьей 514|пункте 1 настоящей статьи|статьёй 514', u): return ('учтено', V + ' (ст. 514)', '')
    if re.search(r'статьи 452|статьи 468|статьей 468|статьи 473|пунктом 3 статьи 473|статьи 479|статьи 479|пунктом 2 статьи 468|пунктом 2 статьи 452', u): return ('учтено', 'nk/nds/zero_rate.py, nk/nds/exempt_list.py, nk/nds/turnover.py (ст. 452, 468, 473, 479)', '')
    if re.search(r'статьи 503|статьей 503|пунктом 1 статьи 503', u): return ('учтено', 'nk/nds/payment.py (ставка, ст. 503)', '')
    if re.search(r'статьи 511|статьей 511|статье 511|пункта 2 статьи 511|пунктом 2 статьи 511', u): return ('учтено', 'nk/eaeu/vat.py is_lease (ст. 511 п. 2); nk/admin/leasing.py', '')
    if re.search(r'статьи 516|статьей 516|пунктом 3 статьи 516', u): return ('учтено', 'nk/eaeu/vat_docs.py lease_import_date (ст. 516 п. 3)', '')
    if re.search(r'статьи 525|статьей 525|пунктом 2 статьи 525', u): return ('учтено', 'nk/eaeu/vat.py (освобождения при импорте, ст. 525)', '')
    if re.search(r'статьи 515|статьёй 515|пунктом 3 статьи 515', u): return ('учтено', 'nk/eaeu/vat.py (место реализации, ст. 515)', '')
    if re.search(r'статьи 518|статьей 518|пунктом 6 статьи 518', u): return ('учтено', 'nk/eaeu/vat_docs.py lease_import_value (ст. 518 п. 6)', '')
    if 'статьей 524' in u: return ('учтено', 'nk/eaeu/vat.py (ст. 524)', '')
    if 'главой 49' in u: return ('учтено', 'nk/nds/credit.py (зачёт НДС, глава 49)', '')
    if 'главе 48' in u: return ('учтено', 'nk/nds/exempt.py, nk/nds/exempt_list.py (необлагаемый оборот и импорт, глава 48)', '')
    if 'статьи 166' in u or 'статьёй 166' in u or 'пунктом 9 статьи 166' in u: return ('учтено', 'nk/admin/audit_proc.py barter_documents_ok (ст. 166 п. 9)', '')
    if 'статьями 120' in u: return ('учтено', 'nk/admin/vat_refund.py (зачёт и возврат, ст. 120-123)', '')
    if 'разделом 21' in u: return ('вне волны', 'раздел 21 (электронная торговля иностранных компаний): пункт 8.9, исполнитель 3', 'не влияет на расчёт nk/eaeu')
    if 'настоящ' in u and 'Кодекса' not in u: return ('учтено', V + ': связь внутри статьи или главы выражена параметрами функций', '')
n = 0
for r in rows:
    if r['глава'] == 'Глава 52' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание'][:60]) for r in rows if r['глава']=='Глава 52' and not r['статус']])
