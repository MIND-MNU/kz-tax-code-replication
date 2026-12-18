import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
ARTS = {'151', '155', '157', '158', '163', '164', '169', '172', '173', '152', '153', '154', '156', '159', '160', '161', '162', '165', '166', '167', '168', '170', '171'}
def rule(r):
    u = r['упоминание']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u): return ('не влияет', 'заголовок следующей главы в конце текста статьи', '')
    if 'подпунктом 1) пункта 1 статьи 88' in u or 'пункта 1 статьи 88' in u: return ('учтено', 'nk/admin/measures.py (приостановление выписки ЭСФ, ст. 88)', '')
    if re.search(r'пункта 2 статьи 156', u): return ('учтено', 'nk/admin/audit_proc.py thematic_topic_valid (ст. 156 п. 2)', '')
    if 'подпунктом 6) пункта 1 статьи 160' in u: return ('учтено', 'nk/admin/audit_proc.py (права по ст. 160 п. 1 пп. 6): доступ к ПО)', '')
    if 'статьёй 182' in u or 'статьей 182' in u or 'порядке, определенном статьей 182' in u: return ('не влияет', 'ст. 182 (понятые при проверке, глава 16, закрыта как процедура): суммы налога не меняет', '')
    if 'пунктом 7 статьи 163' in u: return ('учтено', 'nk/admin/audit_terms.py (вручение акта по ст. 163 п. 7: documents_request_deadline и др.); nk/admin/audit_proc.py audit_end_date', '')
    if 'пунктом 4 статьи 49' in u: return ('учтено', 'nk/admin/documents.py (содержание уведомления, ст. 49 п. 4)', '')
    if 'главы 10' in u: return ('учтено', 'nk/admin/vat_refund.py (глава 10: зачёт и возврат излишне уплаченного)', '')
    if 'пунктом 4 статьи 171' in u: return ('учтено', 'nk/admin/audit_proc.py notification_served_date (ст. 171 п. 4)', '')
    if 'статьи 129' in u or 'статьей 129' in u: return ('учтено', 'nk/admin/vat_refund.py (возврат превышения НДС по ст. 129); nk/admin/audit_proc.py vat_audit_required, vat_audit_periods', '')
    if 'статьям 216 и 245' in u: return ('другой акт', 'ст. 216, 245 Уголовного кодекса РК (мошенничество, ложное предпринимательство): основание отказа в возврате НДС, nk/admin/audit_proc.py vat_refund_amount (criminal_case_216_245); текст УК не нужен', '')
    if 'настоящ' in u and 'Кодекса' not in u: return ('учтено', 'nk/admin/audit_basis.py, nk/admin/audit_proc.py: связь внутри статьи выражена параметрами функций', '')
    return None
n = 0
for r in rows:
    if r['статья'] in ARTS and r['глава'] == 'Глава 15' and not r['статус']:
        x = rule(r)
        if x: r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [(r['статья'], r['упоминание'][:60]) for r in rows if r['статья'] in ARTS and r['глава']=='Глава 15' and not r['статус']])
