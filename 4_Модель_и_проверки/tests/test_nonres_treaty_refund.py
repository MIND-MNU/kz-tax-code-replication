"""Тесты НК ст. 698-701: применение договора и возврат налога нерезиденту."""
from datetime import date
from nk.nonres import treaty_refund as t


def test_698():
    assert t.treaty_applicable(True) and not t.treaty_applicable(False)
    assert not t.treaty_applicable(True, uses_treaty_for_other_nonresident=True)
    assert not t.treaty_applicable(True, agent_paid_tax_from_own_funds=True)


def test_699_right_and_windows():
    assert t.refund_right('agent_withheld') and t.refund_right('branch_no_pe_paid') and t.refund_right('nonresident_paid') and not t.refund_right('x')
    assert t.long_term_contract(12.1) and not t.long_term_contract(12)
    s, e = t.filing_window('works_services', date(2026, 6, 1), tax_paid_date=date(2026, 3, 1))
    assert s == date(2026, 6, 1) and e == date(2029, 12, 31)     # давность 3 года после окончания налогового периода (ст. 65 п. 2, 3)
    s, e = t.filing_window('works_services', date(2026, 6, 1), tax_paid_date=date(2026, 3, 1), large_entrepreneur=True)
    assert e == date(2031, 12, 31)
    s, e = t.filing_window('works_services', date(2027, 6, 1), stage_completed=date(2026, 6, 1), long_term=True, tax_paid_date=date(2026, 3, 1))
    assert s == date(2026, 6, 1)
    s, e = t.filing_window('works_services', date(2026, 6, 1), tax_paid_date=date(2026, 3, 1), treaty_limit_years=3)
    assert e == date(2029, 12, 31)
    s, e = t.filing_window('dividends', None, tax_paid_date=date(2024, 2, 29))
    assert s is None and e == date(2027, 12, 31)
    assert t.filing_window('dividends', None) == (None, None)


def test_699_docs():
    assert 'удостоверение личности' in t.required_documents('individual')
    assert 'учредительные документы или торговый реестр' in t.required_documents('legal')
    assert 'организационная структура группы или акт создания' in t.required_documents('legal', no_charter_documents=True)
    g = t.required_documents('legal', gain=True)
    assert 'документы о купле-продаже с ценами приобретения и реализации' in g and 'документы об оказании услуг' not in g
    assert len(t.required_documents(depositary_receipts_dividends=True)) == 4


def test_699_refusal():
    assert t.refusal_to_review() == {'refused': False, 'reasons': [], 'can_resubmit': False}
    assert t.refusal_to_review(late=True) == {'refused': True, 'reasons': [1], 'can_resubmit': False}
    r = t.refusal_to_review(residency_doc_invalid=True, documents_missing=True, form_or_place_violated=True)
    assert r['reasons'] == [2, 3, 4] and r['can_resubmit']
    assert not t.refusal_to_review(documents_missing=True, repeat_after_refusal_pe_or_own_funds=True)['can_resubmit']
    assert t.refusal_to_review(no_grounds_case=True)['reasons'] == [6]
    assert t.refusal_notice_deadline(date(2026, 3, 2)) == date(2026, 3, 17)


def test_700():
    assert t.review_deadline(date(2026, 3, 2)) == date(2026, 4, 3)
    assert t.review_deadline(date(2026, 3, 2), 5) == date(2026, 4, 10)
    assert t.foreign_query_forces_refusal(2.1, False) and t.foreign_query_forces_refusal(0.5, True) and not t.foreign_query_forces_refusal(2.0, False)
    assert t.decision_amount(150, 50) == 100 and t.decision_amount(50, 150) == 0 and t.decision_amount(150, 50, False) == 0
    assert t.refund_payment_deadline(date(2026, 3, 2)) == date(2026, 4, 17)


def test_701():
    assert t.appeal_deadline(date(2026, 3, 1), reading_64='A') == date(2026, 5, 30)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert t.appeal_deadline(date(2026, 3, 1)) == date(2026, 6, 1)   # 30.05.2026 суббота -> 01.06.2026 (закон «О правовых актах» ст. 14 п. 3 ч. 2)
    assert t.appeal_refusal(late=True) == {'refused': True, 'reasons': [1], 'can_resubmit': False}
    assert t.appeal_refusal(content_invalid=True, documents_missing=True)['can_resubmit']
    assert not t.appeal_refusal(went_to_court=True)['can_resubmit'] and not t.appeal_refusal()['refused']
    assert t.appeal_review_deadline(date(2026, 3, 2)) == date(2026, 4, 17)
    assert t.appeal_refusal_notice_deadline(date(2026, 3, 2)) == date(2026, 3, 17)


def test_702():
    assert t.residency_document_valid('original', True) and not t.residency_document_valid('original', False)
    assert t.residency_document_valid('notarized_copy', True) and not t.residency_document_valid('notarized_copy', False)
    assert t.residency_document_valid('paper_copy_of_electronic', False)
    assert t.residency_document_valid('short_version', False, True) and not t.residency_document_valid('short_version', True, False)
    assert not t.residency_document_valid('photo', True)
    assert t.residency_period((date(2026, 2, 1), date(2026, 8, 1))) == (date(2026, 2, 1), date(2026, 8, 1))
    assert t.residency_period(None, date(2026, 5, 5)) == (date(2026, 1, 1), date(2026, 5, 5))
    assert t.residency_period(None, None, date(2026, 5, 5)) == (date(2026, 1, 1), date(2026, 12, 31))
    assert t.residency_period() is None


def test_703_704():
    assert [t.certificate_place(k) for k in ('legal_no_pe', 'pe', 'individual_self', 'individual_other')] == ['agent', 'pe', 'residence', 'agent']
    assert t.certificate_refused(True) and t.certificate_refused(False, True) and t.certificate_refused(False, False, True) and not t.certificate_refused()
    assert t.certificate_deadline(date(2026, 3, 1)) == date(2026, 3, 11)
    assert t.certificate_deadline(date(2026, 3, 1), date(2026, 3, 20)) == date(2026, 3, 30)
    assert t.assistance_request_allowed(True, True) and not t.assistance_request_allowed(False, True) and not t.assistance_request_allowed(True, False)
    assert not t.assistance_request_allowed(True, True, treaty_provides=False)
    assert t.foreign_assistance_payment(True, 100) == 100 and t.foreign_assistance_payment(False, 100) == 0


def test_late_p9_pp1_reading():
    # Р2-3-12: контракт 10 месяцев (работы завершены 01.12.2026), налог удержан 01.02.2026, заявление 01.07.2026
    kw = dict(income_kind='works_services', works_completed=date(2026, 12, 1), tax_paid_date=date(2026, 2, 1))
    assert t.filed_late_p9_pp1(date(2026, 7, 1), **kw) is True
    assert t.filed_late_p9_pp1(date(2026, 7, 1), reading='B', **kw) is False
    assert t.filed_late_p9_pp1(date(2027, 1, 1), **kw) is False
    assert t.filed_late_p9_pp1(date(2029, 2, 2), reading='B', **kw) is False
    assert t.filed_late_p9_pp1(date(2029, 2, 2), **kw) is False
    assert t.filed_late_p9_pp1(date(2029, 12, 31), reading='B', **kw) is False and t.filed_late_p9_pp1(date(2030, 1, 1), reading='B', **kw) is True



def test_resubmission_windows_e2_19():
    r = t.refusal_to_review(documents_missing=True)
    assert t.resubmission_allowed(r, date(2029, 12, 31), date(2029, 12, 31))
    assert not t.resubmission_allowed(r, date(2030, 1, 1), date(2029, 12, 31))
    assert not t.resubmission_allowed(t.refusal_to_review(late=True), date(2026, 1, 1), date(2029, 12, 31))
    a = t.appeal_refusal(documents_missing=True)
    assert t.appeal_resubmission_deadline(date(2026, 1, 10)) == date(2026, 4, 10)
    assert t.appeal_resubmission_allowed(a, date(2026, 1, 10), date(2026, 4, 10))
    assert not t.appeal_resubmission_allowed(a, date(2026, 1, 10), date(2026, 4, 11))


def test_foreign_assistance_limitation_e2_21():
    assert t.foreign_assistance_payment(True, 100, within_limitation=False) == 0
