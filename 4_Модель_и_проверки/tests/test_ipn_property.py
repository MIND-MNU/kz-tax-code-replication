"""Имущественный доход. Ручной расчёт в комментариях."""
from datetime import date
import pytest
from nk.ipn.property import real_estate_gain, vehicle_gain, held_at_least
from nk.ipn.worker import ipn_scale

A = pytest.approx


def test_two_years_exact_calendar():
    # регистрация 10.03.2024, продажа 10.03.2026: ровно два года -> дохода нет (ст. 382 п. 5 пп. 1)
    assert real_estate_gain(30e6, 20e6, date(2024, 3, 10), date(2026, 3, 10)) == 0


def test_one_day_before_two_years():
    # продажа 09.03.2026: два года не прошло, доход 30 - 20 = 10 млн; налог 10% = 1 000 000
    g = real_estate_gain(30e6, 20e6, date(2024, 3, 10), date(2026, 3, 9))
    assert g == 10e6 and ipn_scale(g) == A(1000000)


def test_calendar_vs_days_leap():
    # 29.02.2024 -> 28.02.2026 по датам: 2 года ещё нет (годовщина 28.02.2026 даёт «да» из-за правила 29 февраля)
    reg, sale = date(2024, 2, 29), date(2026, 2, 28)
    assert held_at_least(reg, sale, 2, 'calendar') is True
    assert held_at_least(reg, sale, 2, 'days') is True      # 730 дней ровно: 2024 високосный -> 730 дней
    sale2 = date(2026, 2, 27)
    assert held_at_least(reg, sale2, 2, 'calendar') is False
    assert held_at_least(reg, sale2, 2, 'days') is False


def test_mode_difference():
    # 10.01.2024 -> 10.01.2026: по датам два года, по дням 731 >= 730: оба «да»; 10.03.2023 -> 10.03.2025: 731 дней
    assert held_at_least(date(2023, 3, 10), date(2025, 3, 10), 2, 'days')
    # 01.03.2024 -> 01.03.2026 = 730 дней: da 365*2 = 730 -> да; 02.03.2024 -> 01.03.2026 = 729: нет
    assert not held_at_least(date(2024, 3, 2), date(2026, 3, 1), 2, 'days')


def test_loss_is_zero():
    assert real_estate_gain(15e6, 20e6, date(2025, 1, 1), date(2025, 6, 1)) == 0


def test_other_real_estate_no_term():
    assert real_estate_gain(50e6, 10e6, date(2010, 1, 1), date(2026, 1, 1), kind='other') == 40e6


def test_abroad_always():
    assert real_estate_gain(50e6, 10e6, date(2010, 1, 1), date(2026, 1, 1), in_kz=False) == 40e6


def test_vehicle_under_year():
    # 8 млн - 6 млн = 2 млн, налог 200 000
    g = vehicle_gain(8e6, 6e6, date(2025, 6, 1), date(2026, 5, 31))
    assert g == 2e6 and ipn_scale(g) == A(200000)


def test_vehicle_over_year():
    assert vehicle_gain(8e6, 6e6, date(2025, 6, 1), date(2026, 6, 1)) == 0


def test_vehicle_foreign():
    assert vehicle_gain(8e6, 6e6, date(2015, 6, 1), date(2026, 6, 1), registered_in_kz=False) == 2e6


def test_spouses_joint_registration_period():
    """НК ст. 383 п. 1 ч. 3: срок владения супругов с даты регистрации общей совместной собственности."""
    from datetime import date
    from nk.ipn.property import real_estate_gain
    # получено по дарению при разводе 2025, но совместная собственность зарегистрирована в 2020: срок больше двух лет
    assert real_estate_gain(8e6, 5e6, date(2025, 1, 1), date(2026, 6, 1), spouses_joint_reg=date(2020, 1, 1)) == 0
    assert real_estate_gain(8e6, 5e6, date(2025, 1, 1), date(2026, 6, 1)) == 3e6


def test_parking_land_fork_r9():
    from datetime import date
    from nk.ipn.property import real_estate_gain
    a = dict(price=8e6, cost=5e6, reg=date(2023, 1, 1), sale=date(2026, 6, 1), kind='land_private', parking_land=True)
    assert real_estate_gain(**a) == 0
    assert real_estate_gain(**a, parking_land_variant='B') == 3e6
