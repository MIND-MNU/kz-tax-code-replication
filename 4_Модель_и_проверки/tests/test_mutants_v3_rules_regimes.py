"""В3-34 п. 3: закрыты выжившие мутанты nk/regimes/rules.py (18 из 139; 133:`>=`->`>` эквивалентен: -0.0 == 0.0)."""
from datetime import date
import pytest
from nk.regimes import rules as r
from nk.ipn.params import Params

LIM = 600000 * Params().mrp


def test_self_employed_object_defaults_p2_art719():
    assert r.self_employed_object(1000.0) == 1000.0 and r.self_employed_object(0.0) == 0.0
    assert r.self_employed_object(100.0, 150.0) == 0.0 and r.self_employed_object(100.0, 40.0) == 60.0


def test_self_employed_deadlines_month_wrap_art720_p4():
    assert r.self_employed_deadlines(date(2026, 12, 31)) == date(2027, 1, 25)
    assert r.self_employed_deadlines(date(2026, 12, 31), platform_agent=True) == date(2027, 1, 15)
    assert r.self_employed_deadlines(date(2026, 11, 30)) == date(2026, 12, 25)
    assert r.self_employed_deadlines(date(2026, 1, 31), True, reading_64='A') == date(2026, 2, 15)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert r.self_employed_deadlines(date(2026, 1, 31), True) == date(2026, 2, 16)   # 15.02.2026 воскресенье


def test_simplified_conditions_default_zero_deductions_art723():
    assert r.simplified_conditions(LIM) is True and r.simplified_conditions(LIM + 0.0005) is False   # без доходов КФХ и совместной деятельности вычет ровно 0
    assert r.simplified_conditions(LIM + 1, farm_income=1) is True and r.simplified_conditions(LIM + 1, joint_activity_income=1) is True


def test_claim_acquirer_income_floor_zero_art725_p10():
    assert r.claim_acquirer_income_725(100.0, 100.0) == 0.0 and r.claim_acquirer_income_725(50.0, 100.0) == 0.0
    assert r.claim_acquirer_income_725(150.0, 100.0) == 50.0


def test_carryback_small_positive_art724_p7():
    assert r.simplified_income_with_carryback(0.5, 0.0) == (0.5, 0.0)
    assert r.simplified_income_with_carryback(0.0, 0.0) == (0.0, 0.0)
    assert r.simplified_income_with_carryback(10.0, -25.0) == (0.0, 15.0)


def test_simplified_rate_limits_art726():
    assert r.simplified_rate(local_change=0.5) == pytest.approx(0.06) and r.simplified_rate(local_change=-0.5) == pytest.approx(0.02)
    for bad in (0.51, -0.51, 0.52):
        with pytest.raises(ValueError):
            r.simplified_rate(local_change=bad)


def test_simplified_deadlines_year_wrap_art727():
    assert r.simplified_deadlines(date(2026, 10, 31)) == {'declaration': date(2026, 12, 15), 'payment': date(2026, 12, 25)}
    assert r.simplified_deadlines(date(2026, 11, 30)) == {'declaration': date(2027, 1, 15), 'payment': date(2027, 1, 25)}
    assert r.simplified_deadlines(date(2026, 12, 31)) == {'declaration': date(2027, 2, 15), 'payment': date(2027, 2, 25)}
    assert r.simplified_deadlines(date(2026, 6, 30))['payment'] == date(2026, 8, 25)


def test_farm_land_zone_limits_art728_p2():
    for z, lim in {1: 5000, 2: 3500, 3: 1500, 4: 500}.items():
        assert r.farm_land_ok({z: lim}) is True and r.farm_land_ok({z: lim + 1}) is False
    assert r.farm_land_ok({}) is False and r.farm_land_ok({1: 0}) is False
    assert r.farm_land_ok({4: 1}) is True                                  # 1 га участок учитывается
    assert r.farm_land_ok({1: 0, 3: 1400, 4: 400}) is False                # зона без участков не поднимает общий предел до 5000 (максимум 1500)
    assert r.farm_land_ok({2: 3000, 3: 500}) is True and r.farm_land_ok({2: 3000, 3: 501}) is False
