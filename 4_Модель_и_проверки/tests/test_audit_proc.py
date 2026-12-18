import pytest
from nk.admin.audit_proc import *


def test_all():
    assert thematic_topic_valid(1) and thematic_topic_valid(35) and not thematic_topic_valid(36) and not thematic_topic_valid(0)
    assert thematic_invoice_check_allowed(False, False, False) and not thematic_invoice_check_allowed(True, False, False) and not thematic_invoice_check_allowed(True, True, False)
    assert thematic_invoice_check_allowed(True, True, True)
    assert vat_excess_verified_together(True) and vat_excess_verified_together(False, True) and not vat_excess_verified_together()
    assert associations_may_join(False, True) and not associations_may_join(True, True) and not associations_may_join(False, False)


def test_start():
    from datetime import date
    assert checked_parties(True)[2] == 'налогоплательщики на участке' and checked_parties(False)[2] == 'налогоплательщик из предписания'
    assert consortium_representative_checked() and indirect_method_right()
    assert unloading_costs_borne_by_taxpayer(7) and unloading_costs_borne_by_taxpayer(15) and not unloading_costs_borne_by_taxpayer(21)
    assert prescription_delivery_deadline(date(2026, 3, 5)) == date(2026, 3, 10) and prescription_delivery_deadline(date(2026, 3, 5), targeted=False) is None
    assert audit_start_date(date(2026, 3, 6), None) == date(2026, 3, 6) and audit_start_date(None, date(2026, 3, 9)) == date(2026, 3, 9)
    assert audit_can_terminate() and not audit_can_terminate(by_taxpayer_application=True) and not audit_can_terminate(criminal_case_closed_in_pretrial=True)
    assert not audit_can_be_suspended_on_appeal(True) and audit_can_be_suspended_on_appeal(False)


def test_time_study_access():
    from datetime import date
    assert len(time_study_mandatory_items()) == 3 and len(time_study_card_fields()) == 6
    assert nonresident_refund_audit_deadline(date(2026, 3, 2)) == date(2026, 3, 16)
    assert may_refuse_access(False, True, True, False, False) and may_refuse_access(True, True, False, False, False) and may_refuse_access(True, True, True, True, False)
    assert not may_refuse_access(True, True, True, False, False) and not may_refuse_access(True, True, True, True, True)
    assert non_admission_act_required(True) and not non_admission_act_required(False)


def test_completion():
    from datetime import date
    assert audit_end_date(date(2026, 3, 1)) == date(2026, 3, 1) and audit_end_date(None, date(2026, 3, 2)) == date(2026, 3, 2) and audit_end_date(None, None, date(2026, 3, 3)) == date(2026, 3, 3)
    assert act_copies_min() == 2
    assert liquidation_obligations_in_act_appendix(500)['penalty'] == 0
    assert notification_required(1) and not notification_required() and notification_required(0, 0, 5)
    assert notification_served_date(electronic_read=date(2026, 5, 1)) == date(2026, 5, 1) and notification_served_date(mail_mark=date(2026, 5, 9)) == date(2026, 5, 9)
    assert notification_served_date(returned_mail_date=date(2026, 5, 20)) == date(2026, 5, 20)
    d = deferral_installments(4_000_000, True)
    assert d['allowed'] and d['installments'] == [1_000_000] * 4 and d['workdays'] == [15, 30, 45, 60]
    assert not deferral_installments(4_000_000, True, excise_or_withholding=True)['allowed'] and not deferral_installments(1, False)['allowed']
    assert deferral_penalty(4_000_000, 0.001, [21, 42, 63, 84]) == pytest.approx((4e6 * 21 + 3e6 * 21 + 2e6 * 21 + 1e6 * 21) * 0.001)
    assert administrative_proceedings_barred(True, False) and not administrative_proceedings_barred(True, True) and not administrative_proceedings_barred(True, False, ('late_reply',))


def test_vat_audit():
    assert vat_audit_required(refund_demand=True) and vat_audit_required(recheck_of_returned=True) and not vat_audit_required()
    # было [202603] и [202401, 202402, 202606] (месяцы как переданы); по норме налоговый период по НДС календарный квартал (ст. 504), квартал первым
    # месяцем: I квартал 2026 = 202601; 202401 и 202402 один I квартал 2024; 202606 II квартал = 202604 (I11b)
    assert vat_audit_periods('application', application_period=202603) == [202601]
    assert vat_audit_periods('demand', demand_period=202606, unchecked_periods=[202401, 202402]) == [202401, 202604]
    assert vat_audit_periods('returned_recheck', returned_periods=[202501]) == [202501]
    assert currency_proceeds_required('export') and not currency_proceeds_required('export', offshore_psa_in_kind=True) and not currency_proceeds_required('other')
    assert not currency_proceeds_required('export', psa_before_2009_unstable_condensate=True)
    assert barter_documents_ok(False, True, import_declaration=True) and not barter_documents_ok(False, True)
    assert barter_documents_ok(True, True, loan_in_kind_contract=True, import_notice=True) and not barter_documents_ok(True, True, loan_in_kind_contract=True)
    assert vat_refund_amount(100e6, ('supplier_arrears',)) == {'refund': 0.0, 'denied_by': ['supplier_arrears']}
    assert vat_refund_amount(100e6, (), 70e6)['refund'] == 70e6 and vat_refund_amount(100e6)['refund'] == 100e6
    assert len(REFUND_DENIAL_REASONS) == 7
    assert export_evidence_ok(True) and export_evidence_ok(False, True, True, True) and not export_evidence_ok(False, True, False, True) and export_evidence_ok(False, True, False, False)


def test_audit_end_electronic_and_indirect():
    from datetime import date
    from nk.admin.audit_proc import audit_end_date
    from nk.admin.audit_terms import indirect_method_applies_to_individual
    wk = lambda d: d.weekday() < 5
    assert audit_end_date(electronic_read=date(2026, 3, 3), electronic_sent=date(2026, 3, 2), is_workday=wk) == date(2026, 3, 3)
    assert audit_end_date(electronic_sent=date(2026, 3, 6), is_workday=wk) is None      # без ознакомления электронное направление не вручение (Е2-10)
    assert audit_end_date(electronic_sent=date(2026, 3, 2), mail_mark=date(2026, 3, 10), is_workday=wk) == date(2026, 3, 10)
    assert audit_end_date(mail_mark=date(2026, 3, 10)) == date(2026, 3, 10)
    assert audit_end_date(act_delivered_personally=date(2026, 3, 5), mail_mark=date(2026, 3, 10)) == date(2026, 3, 5)
    assert indirect_method_applies_to_individual(1_000_000, 5_000_000) and not indirect_method_applies_to_individual(1_000_000, 5_000_000, 4_000_000)


def test_barter_loan_and_periods_and_refund_b():
    from nk.admin.audit_proc import barter_documents_ok, vat_audit_periods, vat_refund_amount
    assert barter_documents_ok(True, True, import_notice=True) and not barter_documents_ok(True, True)
    assert barter_documents_ok(True, False, loan_in_kind_contract=True, import_notice=True, operation='loan_in_kind')
    assert not barter_documents_ok(True, True, import_notice=True, operation='loan_in_kind')
    # было [202401, 202606]; квартал первым месяцем (ст. 504, I11b): 202606 -> 202604
    assert vat_audit_periods('demand', demand_period=202606, unchecked_periods=[202001, 202401], limitation_start=202101) == [202401, 202604]
    # было по месяцам [202511, 202512, 202601, 202602]; по норме налоговый период НДС календарный квартал (ст. 504, ст. 166 п. 4):
    # IV квартал 2025 (202510) и период заявления 202602
    # I11b: и период заявления первым месяцем квартала: 202602 -> 202601 (было [202510, 202602])
    assert vat_audit_periods('application', application_period=202602, start_period=202511) == [202510, 202601]
    assert vat_refund_amount(100e6, ('supplier_arrears',), reading='B', affected_part=30e6)['refund'] == 70e6
