"""11.32 (В3-34): nk/admin/vat_refund.py, мутанты, выжившие в полном прогоне (159 мест, 45 выжило, остальные эквивалентны: нулевые умолчания max(..., 0.0))."""
from datetime import date, timedelta
import pytest
from nk.admin import vat_refund as V

MON = date(2026, 3, 2)   # понедельник


def wk(d):
    return d.weekday() < 5


def test_refund_deadlines_in_workdays():
    # НК ст. 127 п. 4: 15 рабочих дней; ст. 128 п. 5: 55 рабочих дней и 10 рабочих дней со дня вручения заключения; ст. 125 п. 6 ч. 2: 10 рабочих дней
    assert V.refund_deadline('simplified', MON, wk) == MON + timedelta(weeks=3)                  # 23.03.2026 (день начала не считается, ст. 64 п. 1)
    assert V.refund_deadline('thematic', MON, wk) == MON + timedelta(weeks=11)                 # 18.05.2026
    assert V.refund_deadline('conclusion', MON, wk) == MON + timedelta(weeks=2)                  # 16.03.2026
    assert V.refund_deadline('no_application', MON, wk) == MON + timedelta(weeks=2)
    assert (V.THEMATIC_DAYS, V.CONCLUSION_DAYS, V.NO_APPLICATION_DAYS) == (55, 10, 10)


def test_investment_refund_twenty_equal_parts():
    # НК ст. 129 п. 9 пп. 1): двадцать налоговых периодов равными долями
    s = V.investment_refund_schedule(100.0)
    assert V.INVESTMENT_PERIODS == 20 and len(s) == 20 and s == [5.0] * 20


def test_grant_and_diplomatic_refund_days():
    # НК ст. 130 п. 2 и ст. 131 п. 6: тридцать рабочих дней
    assert (V.GRANT_REFUND_DAYS, V.DIPLOMATIC_REFUND_DAYS) == (30, 30)


def test_limitation_boundary_art65_p2():
    # НК ст. 65 п. 2 пп. 2): три года для остальных; ровно три года ещё в пределах срока, дальше нет
    assert V.offset_or_refund_allowed('tax', years_since_payment=3.0) is True
    # было: 3,5 года при давности 3 года: False; по норме срок идёт с года, следующего за годом уплаты (НК ст. 122 п. 5), исход зависит от дня уплаты: ValueError, нужны даты (пачка p04)
    with pytest.raises(ValueError):
        V.offset_or_refund_allowed('tax', years_since_payment=3.5)
    assert V.offset_or_refund_allowed('tax', years_since_payment=4.0) is False
    assert V.offset_or_refund_allowed('tax', years_since_payment=3.5, limitation_years=5) is True


def test_state_duty_refund_share_art120_p4():
    # НК ст. 120 п. 4 пп. 4): суды первой и апелляционной инстанций: в полном объёме; кассация 50%; пп. 5): полностью
    assert V.state_duty_refund_share('first_appeal') == 1.0 and V.state_duty_refund_share('full') == 1.0
    assert V.state_duty_refund_share('cassation') == 0.5


def test_unconfirmed_refund_repayment_art125_p11():
    # НК ст. 125 п. 11: возвращённая сумма и выплаченные пени платятся с пенями: (1000 + 200) x (1 + 1,25 x 1,5 / 365), 10 дней по 15%
    base = 1000.0 + 200.0
    assert abs(V.unconfirmed_refund_repayment(1000.0, [0.15] * 10, 200.0) - (base + base * 1.25 * 1.5 / 365)) < 1e-9
    assert V.unconfirmed_refund_repayment(-5.0, [0.15], 0.0) == 0.0


def test_diplomatic_threshold_8_mrp_default_mrp_4325():
    # НК ст. 131 п. 3: счёт-фактура не менее 8-кратного МРП, МРП 2026 4 325 (8 x 4 325 = 34 600); п. 2: предел возврата
    assert V.diplomatic_vat_refund_amount(100.0, 34_600.0) == 100.0 and V.diplomatic_vat_refund_amount(100.0, 34_599.0) == 0.0
    assert V.diplomatic_vat_refund_amount(100.0, 34_600.0, restriction_cap=40.0) == 40.0
    assert V.diplomatic_vat_refund_amount(100.0, 5_000.0, utilities=True) == 100.0


def test_constant_sales_three_periods():
    # НК ст. 126 п. 2: три последовательных периода, в каждом доля не менее 70%
    assert not V.constant_zero_rate_sales([0.7, 0.7]) and V.constant_zero_rate_sales([0.7, 0.7, 0.7])
    assert V.constant_zero_rate_sales([0.1, 0.9, 0.7, 0.7, 0.7]) and not V.constant_zero_rate_sales([0.7, 0.69, 0.7])
    assert V.constant_zero_rate_sales([0.7, 0.5, 0.7, 0.7, 0.7])   # берутся последние три периода, не четыре
