import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
ARTS = {'527', '528', '529', '530', '531', '532', '533'}
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'главы 20' in u: return ('учтено', 'nk/admin/np_invoice.py, nk/nds/invoice.py (параграф 1 главы 20, счета-фактуры)', '')
    if 'статьи 207' in u: return ('учтено', 'nk/admin/np_invoice.py (ст. 207 п. 2: форма и порядок счёта-фактуры)', '')
    if 'пунктом 7 статьи 530' in u: return ('учтено', 'nk/eaeu/vat_docs.py confirmation_deadline, commission_import_credit (ст. 530 п. 7)', '')
    if 'подпунктом 1) пункта 3 статьи 532' in u: return ('битая', 'ст. 532 п. 3 не содержит пп. 1) о методе удаления: метод удаления в пп. 1) п. 4 ст. 532; nk/eaeu/vat_docs.py withdrawal_method', 'Н2-4-45')
    if 'пунктами 2 и 3 статьи 533' in u: return ('учтено', 'nk/eaeu/vat_docs.py return_of_goods_treatment (ст. 533 п. 2, 3)', '')
    if 'подпункте 1) пункта 1 статьи 521' in u: return ('учтено', 'nk/eaeu/vat.py (плательщик при экспорте в ЕАЭС, ст. 521 п. 1 пп. 1))', '')
    if 'статьей 506' in u: return ('учтено', 'nk/nds/payment.py (срок уплаты НДС, ст. 506)', '')
    if 'статьями 120' in u: return ('учтено', 'nk/admin/vat_refund.py (зачёт и возврат, ст. 120-122)', '')
    if 'пункта 2 статьи 530' in u: return ('учтено', 'nk/eaeu/vat_docs.py import_notice_deadline, lease_documents_schedule (документы ст. 530 п. 2)', '')
    if 'главой 51' in u: return ('учтено', 'nk/nds/payment.py (глава 51: исчисление и уплата НДС)', '')
    if 'статьи 525' in u or 'статьей 525' in u: return ('учтено', 'nk/eaeu/vat.py (освобождения при импорте из ЕАЭС, ст. 525)', '')
    if 'статьи 528' in u: return ('учтено', 'nk/eaeu/vat_docs.py import_vat_payer (ст. 528)', '')
    if 'статьи 509' in u or 'статьей 509' in u: return ('учтено', 'nk/nds/credit_methods.py (уплата НДС методом зачёта при импорте, ст. 509)', '')
    if 'пунктом 2 статьи 533' in u: return ('учтено', 'nk/eaeu/vat_docs.py return_of_goods_treatment (ст. 533 п. 2), paper_notice_required (amendment_art533_p2)', '')
    if 'пунктом 8 статьи 518' in u: return ('вне волны', 'ст. 518 п. 8 (корректировка цены при бартере, давальческом сырье, лизинге): пункт 8.4а, не разобран; nk/eaeu/vat_docs.py price_increase_notice_deadline', 'после 8.4а уточнить')
    if 'настоящ' in u and 'Кодекса' not in u: return ('учтено', 'nk/eaeu/vat_docs.py: связь внутри статьи или главы выражена параметрами функций', '')
n = 0
for r in rows:
    if r['статья'] in ARTS and r['глава'] == 'Глава 52' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание'][:50]) for r in rows if r['статья'] in ARTS and r['глава']=='Глава 52' and not r['статус']])
