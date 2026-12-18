"""В3-105 п. 3: nk/admin/vat_refund.py, места 13, 63, 74, 104, 110, 38-40, 44, 49, 50: нулевые умолчания и нижние границы 0.
Эквивалентно (место 17): project_cost = 0,0 против 0,001 в refund_schedule_kind: обе величины меньше порога 150 000 000 МРП, график тот же.
Нормы: НК ст. 126 п. 1, 2; ст. 122 п. 2, 4; ст. 120 п. 3; ст. 125 п. 3, 11; ст. 129 п. 2."""
import pytest
from nk.admin import vat_refund as V

A = pytest.approx


def test_intl_transport_credit_period_default_zero():
    """НК ст. 126 п. 2: удельный вес x зачёт за период; зачёт не задан (0): возврату подлежит 0, а не 0,001."""
    assert V.refundable_excess(100.0, 0.0, True, 0.5) == A(0.0, abs=1e-12)
    assert V.refundable_excess(100.0, 0.0, True, 0.5, 40.0) == A(20.0, abs=1e-12)


def test_nonconstant_no_credit_zero_refund():
    """НК ст. 126 п. 1: при непостоянной реализации и нулевом (или отрицательном) зачёте возврат 0, не 0,001."""
    assert V.refundable_excess(100.0, 0.0, False) == A(0.0, abs=1e-12)
    assert V.refundable_excess(100.0, -5.0, False) == A(0.0, abs=1e-12)


def test_auto_offset_negative_overpaid_gives_zero():
    """НК ст. 122 п. 2: излишне уплаченной суммы нет (отрицательная): зачёта нет, остаток 0."""
    r = V.auto_offset(-5.0, {'current_same_type_due': 10.0, 'fines': 3.0})
    assert all(v == A(0.0, abs=1e-12) for v in r.values())


def test_refund_after_offset_floors_at_zero():
    """НК ст. 122 п. 4: при отрицательной переплате или отрицательной задолженности зачёт 0, возврат без прибавки 0,001."""
    r = V.refund_after_offset(-5.0, 10.0)
    assert r['offset'] == A(0.0, abs=1e-12) and r['refund'] == A(0.0, abs=1e-12)
    r = V.refund_after_offset(100.0, -5.0)
    assert r['offset'] == A(0.0, abs=1e-12) and r['refund'] == A(100.0, abs=1e-12)
    r = V.refund_after_offset(100.0, 30.0)
    assert r['offset'] == A(30.0) and r['refund'] == A(70.0)


def test_overpaid_p3_negative_paid_zero():
    """НК ст. 120 п. 3: уплаченная сумма отрицательная при выполненном условии: излишне уплаченной 0, не 0,001."""
    assert V.overpaid_amount_p3('state_duty', -5.0, action_not_done=True) == A(0.0, abs=1e-12)
    assert V.overpaid_amount_p3('state_duty', 10000.0, action_not_done=True) == A(10000.0)


def test_excess_after_exclusions_defaults_zero():
    """НК ст. 125 п. 3: исключения не заданы: превышение 100 остаётся 100 (каждое исключение по умолчанию 0)."""
    assert V.excess_after_exclusions(100.0) == A(100.0, abs=1e-12)
    assert V.excess_after_exclusions(100.0, credit_agri_procurement_invoices=10.0) == A(90.0, abs=1e-12)
    assert V.excess_after_exclusions(100.0, credit_minerals_in_kind=10.0) == A(90.0, abs=1e-12)
    assert V.excess_after_exclusions(100.0, credit_additional_periods=10.0) == A(90.0, abs=1e-12)


def test_unconfirmed_refund_repayment_default_penalties_zero():
    """НК ст. 125 п. 11: выплаченные пени не заданы (0): к уплате ровно возвращённая сумма при нулевых пенях."""
    assert V.unconfirmed_refund_repayment(1000.0, []) == A(1000.0, abs=1e-12)


def test_refundable_credit_part_129_defaults_zero():
    """НК ст. 129 п. 2: части зачёта по умолчанию 0: возврат 0; по каждой части отдельно."""
    assert V.refundable_credit_part_129() == A(0.0, abs=1e-12)
    assert V.refundable_credit_part_129(credit_exploration_and_development=7.0) == A(7.0, abs=1e-12)
    assert V.refundable_credit_part_129(credit_construction=7.0) == A(7.0, abs=1e-12)


def test_schedule_kind_default_cost_not_big():
    assert V.refund_schedule_kind('construction') == 'installments_20'


def test_negative_excess_gives_zero_refund():
    """НК ст. 126 п. 1: отрицательного превышения нет: возврату 0 при постоянной и непостоянной реализации."""
    assert V.refundable_excess(-5.0, 100.0, True) == A(0.0, abs=1e-12)
    assert V.refundable_excess(-5.0, 100.0, False) == A(0.0, abs=1e-12)


# --- часть 15: места 113-158, нижняя граница 0 у отрицательных входов (НК ст. 120 п. 3, ст. 122 п. 2, ст. 124 п. 1, 3, ст. 125 п. 3, ст. 126 п. 1, 2, ст. 129 п. 2, ст. 131 п. 2) ---

def test_st120_p3_treaty_refund_negative_paid_is_zero_not_tenth_of_tiyn():
    r = V.overpaid_amount_p3('nonresident_income_tax_treaty', -5.0, treaty_refundable=-3.0, treaty_refund=True)
    assert r == 0.0 and type(r) is float
    assert V.overpaid_amount_p3('state_duty', -5.0, action_not_done=True) == 0.0


def test_st121_refund_cap_negative_values_give_zero():
    assert V.refund_cap(-5.0, 100.0) == 0.0
    assert V.refund_cap(5.0, -100.0) == 0.0


def test_st124_p3_negative_overdue_obligation_counts_as_zero():
    # было: отрицательное обязательство обрезалось до 0 (зачёт 0); по норме обязательство п. 3 либо есть, либо нет: ValueError (НК ст. 124 п. 3, пачка p04)
    with pytest.raises(ValueError):
        V.excess_in_kind_volume(10.0, 5.0, -3.0)
    r = V.excess_in_kind_volume(10.0, 5.0, 0.0)
    assert r == {'excess': 5.0, 'offset': 0.0, 'excess_left': 5.0, 'obligation_left': 0.0}


def test_st126_p1_p2_negative_excess_or_credit_give_zero():
    assert V.refundable_excess(-5.0, 10.0, True) == 0.0
    assert V.refundable_excess(5.0, -10.0, False) == 0.0
    assert V.refundable_excess(-5.0, 10.0, False, intl_transport_volume_share=0.5, credit_period=100.0) == 0.0


def test_st122_p2_auto_offset_negative_claim_counts_as_zero():
    r = V.auto_offset(100.0, {'arrears_same_type': -50.0})
    assert r['arrears_same_type'] == 0.0 and r['remainder'] == 100.0
    r2 = V.auto_offset(100.0, {'arrears_same_type': 30.0, 'penalties': -7.0})
    assert r2['penalties'] == 0.0 and r2['remainder'] == 70.0


def test_st125_p3_negative_excess_and_negative_exclusions_are_zero():
    assert V.excess_after_exclusions(-5.0) == 0.0
    assert V.excess_after_exclusions(10.0, credit_agri_procurement_invoices=-3.0) == 10.0
    assert V.excess_after_exclusions(10.0, 4.0, -3.0, 2.0) == 4.0


def test_st129_p2_negative_credits_and_negative_excess_give_zero():
    assert V.refundable_credit_part_129(-1.0, -2.0) == 0.0
    assert V.refundable_credit_part_129(3.0, 2.0, excess=-5.0) == 0.0
    assert V.refundable_credit_part_129(3.0, 2.0, excess=4.0) == 4.0


def test_st131_p2_negative_restriction_cap_gives_zero():
    assert V.diplomatic_vat_refund_amount(1000.0, 100000.0, restriction_cap=-5.0) == 0.0
