"""Тесты НК ст. 708-714."""
import pytest
from nk.nonres import mgmt_expenses as m


def test_708():
    assert m.allocable_expense(1000, 100, 200, 50) == 650 and m.allocable_expense(100, 500) == 0
    assert m.method_choice_valid(['direct', 'direct']) and m.method_choice_valid([]) and not m.method_choice_valid(['direct', 'proportional']) and not m.method_choice_valid(['x'])
    assert m.deduction_allowed(True, True, True)
    assert not m.deduction_allowed(False, True, True) and not m.deduction_allowed(True, False, True) and not m.deduction_allowed(True, True, False) and not m.deduction_allowed(True, True, True, False)


def test_709():
    assert m.indicator_by_income(100, 400) == 0.25 and m.indicator_by_income(100, 0) == 0
    cv = m.indicator_average(100, 400, 50, 100, 30, 300)
    assert cv == pytest.approx((0.25 + 0.5 + 0.1) / 3)
    assert m.indicator_average(1, 0, 1, 0, 1, 0) == 0
    assert m.proportional_deduction(1000, 0.25) == 250 and m.proportional_deduction(1000, 1.5) == 1000
    assert m.proportional_deduction(1000, 0.25, treaty_allows=False) == 0 and m.proportional_deduction(1000, 0.25, documents_ok=False) == 0
    assert m.proportional_deduction(1000, 0.25, foreign_accounting_method_differs=True) == 0


def test_710():
    assert m.period_coefficients(12, 6, 6) == (0.5, 0.5) and m.period_coefficients(0, 1) == (0.0, 0.0)
    assert m.adjusted_reporting(1200, 2400, 12, 6, 6) == 1800
    assert m.adjusted_reporting(1200, 0, 12, 12) == 1200


def test_711():
    assert m.direct_deduction(500, True) == 500
    assert m.direct_deduction(500, False) == 0 and m.direct_deduction(500, True, documents_ok=False) == 0 and m.direct_deduction(500, True, treaty_allows=False) == 0


def test_712():
    assert m.intl_transport_exemption_allowed(True, True, True) and not m.intl_transport_exemption_allowed(True, True, False)
    assert not m.intl_transport_exemption_allowed(False, True, True) and not m.intl_transport_exemption_allowed(True, False, True)
    assert m.intl_transport_expenses('direct', direct_expenses=70) == 70
    assert m.intl_transport_expenses('proportional', transport_income=300, total_income=1000, total_expenses=500) == 150
    assert m.intl_transport_expenses('proportional', transport_income=300, total_income=0, total_expenses=500) == 0
    with pytest.raises(ValueError):
        m.intl_transport_expenses('x')


def test_713_714():
    assert m.pe_net_income_treaty_rate(1000, 0.05, True, True, True) == 50
    assert m.pe_net_income_treaty_rate(1000, 0.05, True, True, False) == 150
    assert m.pe_net_income_treaty_rate(1000, 0.05, False, True, True) == 150
    assert m.pe_net_income_treaty_rate(1000, None, True, True, True) == 150
    assert m.individual_treaty_exemption(True, True, True, 200) == {'tax_now': 0.0, 'refund_right': 0.0}
    assert m.individual_treaty_exemption(True, True, False, 200) == {'tax_now': 200, 'refund_right': 200}
    assert m.individual_treaty_exemption(False, True, True, 200) == {'tax_now': 200, 'refund_right': 0.0}


def test_712_method_change_and_late_treaty_e2_22():
    from nk.nonres import mgmt_expenses as m
    assert m.expense_method_change_allowed('direct', 'direct', False, False)
    assert not m.expense_method_change_allowed('direct', 'proportional', False, True)
    assert not m.expense_method_change_allowed('direct', 'proportional', True, False)
    assert m.expense_method_change_allowed('direct', 'proportional', True, True)
    assert m.expense_method_change_allowed('direct', 'proportional', 'superior', True)
    assert not m.expense_method_change_allowed('direct', 'proportional', 'authorized', True)   # ст. 712 п. 3 ч. 2: кроме уполномоченного органа
    assert m.late_treaty_application(15_000_000, 5_000_000, True, True, True) == 10_000_000
    assert m.late_treaty_application(15_000_000, 5_000_000, False, True, True) == 0
    assert m.late_treaty_application(15_000_000, 5_000_000, True, True, False) == 0
