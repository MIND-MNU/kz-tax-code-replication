from datetime import date
from nk.admin.audit_basis import *


def test_period():
    assert audit_form_valid('complex') and not audit_form_valid('other')
    assert checked_period_ok(date(2023, 12, 31), date(2026, 3, 1), 3) and not checked_period_ok(date(2023, 2, 28), date(2026, 3, 1), 3)
    assert checked_period_ok(date(2021, 12, 31), date(2026, 3, 1), 5) and not checked_period_ok(date(2020, 12, 31), date(2026, 3, 1), 5)
    assert period_excluded_by_tax_audit('complex', True) and not period_excluded_by_tax_audit('complex', True, reorganization_or_liquidation=True)
    assert period_excluded_by_tax_audit('thematic', True, own_request_or_complaint=True) and not period_excluded_by_tax_audit('thematic', True)
    assert not period_excluded_by_tax_audit('complex', True, monitoring=True) and not period_excluded_by_tax_audit('complex', True, subsoil_user=True)
    assert not period_excluded_by_tax_audit('complex', True, excise_or_biofuel=True) and not period_excluded_by_tax_audit('complex', False)
    assert not period_excluded_by_tax_audit('counter', True)


def test_burden():
    assert not complex_audit_allowed(0.90) and complex_audit_allowed(0.899) and complex_audit_allowed(0.95, own_request=True)
    assert complex_audit_allowed(1.2, criminal_procedure=True) and complex_audit_allowed(1.2, prosecutor_demand=True)


def test_grounds():
    assert audit_grounds(taxpayer_application=True) and audit_grounds(subsoil_contract_expired=True) and not audit_grounds(subsoil_contract_expired=True, subsoil_reissued_to_licence=True)
    assert not audit_grounds()
    assert repeat_audit_allowed(taxpayer_request_or_complaint=True) and not repeat_audit_allowed(criminal_procedure=True, court_appeal_pending=True) and not repeat_audit_allowed()
    assert audit_in_horizontal_monitoring_allowed('transfer_pricing') and audit_in_horizontal_monitoring_allowed('kkm') and not audit_in_horizontal_monitoring_allowed('complex')
    assert not audit_in_horizontal_monitoring_allowed(None) and len(HORIZONTAL_ALLOWED_TOPICS) == 14
    assert prescription_required(True) and not prescription_required(False)


def test_prescription():
    assert 'идентификационные данные' in prescription_contents(True, 'complex') and 'виды налогов не указываются' in prescription_contents(True, 'complex')
    assert 'вопросы' in prescription_contents(False, 'thematic') and prescription_contents(True, 'time_study').count('срок') == 1
    assert prescription_signer('counter') == 'руководитель или заместитель' and prescription_signer('complex') == 'руководитель'
    assert additional_prescription_needed(term_extended=True) and additional_prescription_needed(period_changed=True) and not additional_prescription_needed()


def test_prescription_contents_questions():
    from nk.admin.audit_basis import prescription_contents, additional_prescription_contents
    assert 'вопросы, подлежащие проверке' in prescription_contents(True, 'thematic')
    assert 'вопросы, подлежащие проверке' not in prescription_contents(True, 'time_study')
    assert len(additional_prescription_contents()) == 2


def test_time_study_terms_and_documents_extension():
    from datetime import date
    from nk.admin.audit_terms import audit_max_workdays, suspension_excluded_from_audit_term, documents_requirement_deadline
    assert audit_max_workdays('single_location', extended_by='higher', form='time_study') == 30
    assert audit_max_workdays('single_location', extended_by='higher') == 50
    assert not suspension_excluded_from_audit_term(monitored=True, form='time_study') and suspension_excluded_from_audit_term(monitored=True)
    assert documents_requirement_deadline(date(2026, 3, 2)) == date(2026, 3, 16) and documents_requirement_deadline(date(2026, 3, 2), extended=True) == date(2026, 4, 13)
