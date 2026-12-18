"""Тесты НК ст. 705-707: самостоятельное применение договора агентом."""
from datetime import date
import pytest
from nk.nonres import treaty_agent as a


def test_705_deadlines():
    assert a.residency_document_deadline(2026) == date(2027, 3, 31)
    assert a.residency_document_deadline(2026, tax_audit_end=date(2027, 2, 15)) == date(2027, 2, 8)
    assert a.residency_document_deadline(2026, tax_audit_end=date(2027, 9, 1)) == date(2027, 3, 31)
    assert a.copy_of_residency_document_deadline(date(2027, 3, 31)) == date(2027, 4, 5)


def test_705_exemption():
    assert a.full_exemption_allowed('other', True, True)
    assert not a.full_exemption_allowed('other', False, True) and not a.full_exemption_allowed('other', True, False) and not a.full_exemption_allowed('other', True, True, False)
    for g in a.EXCLUDED_FROM_705:
        assert not a.full_exemption_allowed(g, True, True)
    assert a.services_documents_ok(True, True) and not a.services_documents_ok(False, True) and not a.services_documents_ok(True, False)
    assert a.services_documents_ok(True, True, True) and not a.services_documents_ok(True, True, False)
    assert a.joint_activity_share_exempt(1000, 0.4, False) == 400 and a.joint_activity_share_exempt(1000, 0.4, True) == 0
    assert a.joint_activity_share_exempt(1000, 1.5, False) == 1000


def test_withholding_with_treaty():
    assert a.withholding_with_treaty(1000, 150, 0.05, True) == pytest.approx(50)
    assert a.withholding_with_treaty(1000, 150, 0.0, True) == 0
    assert a.withholding_with_treaty(1000, 150, 0.05, False) == 150
    assert a.withholding_with_treaty(1000, 150, 0.05, True, own_funds=True) == 150
    assert a.withholding_with_treaty(1000, 150, None, True) == 150


def test_706_707():
    assert a.article706_conditions(True, True, True, False, True)
    for i in range(5):
        args = [True, True, True, False, True]
        args[i] = not args[i]
        assert not a.article706_conditions(*args)
    assert a.intermediary_interest_ok(True, True) and not a.intermediary_interest_ok(False, True) and not a.intermediary_interest_ok(True, False)
    assert a.excess_withheld_refund(150, 50) == 100 and a.excess_withheld_refund(50, 150) == 0 and a.excess_withheld_refund(150, 50, False) == 0
    assert a.additional_calculation_credit(100) == 100 and a.additional_calculation_credit(-1) == 0
    assert a.depositary_receipts_reduced_rate_ok(True, True, True) and not a.depositary_receipts_reduced_rate_ok(False, True, True)
    assert not a.depositary_receipts_reduced_rate_ok(True, False, True) and not a.depositary_receipts_reduced_rate_ok(True, True, False)


def test_excess_refund_conditions_e2_21():
    from datetime import date
    assert a.excess_withheld_refund(150, 50, agent_remitted_to_budget=False) == 0
    assert a.excess_withheld_refund(150, 50, documents_presented=False) == 0
    assert a.excess_withheld_refund(150, 50, last_remittance=date(2026, 3, 10), today=date(2029, 3, 10)) == 100
    # было: today=11.03.2029 -> 0 (срок 10.03.2029 без переноса); по норме 10.03.2029 суббота, срок переносится на понедельник 12.03.2029 (НК ст. 64 п. 2 ч. 2)
    assert a.excess_withheld_refund(150, 50, last_remittance=date(2026, 3, 10), today=date(2029, 3, 12)) == 100
    assert a.excess_withheld_refund(150, 50, last_remittance=date(2026, 3, 10), today=date(2029, 3, 13)) == 0
