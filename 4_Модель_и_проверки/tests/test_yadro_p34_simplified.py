"""Правки ядра p34: nk/regimes/core.py::simplified_year, simplified_eligible (НК ст. 716 п. 11, ст. 722-726)."""
from datetime import date

import pytest

from nk.ipn.params import Params
from nk.regimes.core import simplified_year, simplified_eligible

A = pytest.approx
M = 216_250_000          # 600 000 МРП / 12 = 2 595 000 000 / 12 (МРП 4 325, ст. 723 п. 1 пп. 1))


# --- превышение предела (ст. 716 п. 11 ч. 2, 3; ст. 723 п. 1 пп. 1)) ---
def test_limit_exactly_reached_full_year_taxed():
    # доход года ровно 2 595 000 000: предел не превышен, 4% x 2 595 000 000 = 103 800 000 (ст. 726)
    r = simplified_year([M] * 12, [0] * 12)
    assert r['tax'] == A(103_800_000) and r['eligible'] and r['exceed_month'] is None and r['general_income'] == 0


def test_limit_exceeded_in_december_whole_month_general():
    # ст. 716 п. 11 ч. 3: сделка декабря 216 250 001 превышает предел, её доход уже в общеустановленном порядке:
    # 4% x 216 250 000 x 11 = 95 150 000; в общеустановленный порядок 216 250 001
    r = simplified_year([M] * 11 + [M + 1], [0] * 12)
    assert r['tax'] == A(95_150_000) and not r['eligible'] and r['exceed_month'] == 12
    assert r['general_income'] == A(216_250_001)
    assert r['halves'] == [A(6 * M * 0.04), A(5 * M * 0.04)]


def test_limit_exceeded_until_limit_variant():
    # excess_month='until_limit': в декабре на упрощёнке остаток предела 216 250 000, сверх него 1 тг: налог 103 800 000
    r = simplified_year([M] * 11 + [M + 1], [0] * 12, excess_month='until_limit')
    assert r['tax'] == A(103_800_000) and r['general_income'] == A(1.0) and r['exceed_month'] == 12


def test_limit_exceeded_midyear_later_months_general():
    # 500 000 000 в месяц: на конец 6-го месяца 3 000 000 000 > 2 595 000 000, превышение в июне;
    # упрощёнка январь-май: 4% x 2 500 000 000 = 100 000 000, второе полугодие 0
    r = simplified_year([500_000_000] * 12, [0] * 12)
    assert r['exceed_month'] == 6 and r['tax'] == A(100_000_000) and r['halves'][1] == 0
    assert r['general_income'] == A(3_500_000_000)


def test_bad_excess_month_value():
    with pytest.raises(ValueError):
        simplified_year([1] * 12, [0] * 12, excess_month='half')


# --- ставка ст. 726 ч. 2-4 ---
def test_rate_bounds_inclusive():
    assert simplified_year([1_000_000] * 12, [0] * 12, rate=0.06)['tax'] == A(12_000_000 * 0.06)
    assert simplified_year([1_000_000] * 12, [0] * 12, rate=0.02)['tax'] == A(12_000_000 * 0.02)
    assert simplified_year([1_000_000] * 12, [0] * 12, rate=0.04 * 1.5)['tax'] == A(720_000)


@pytest.mark.parametrize('rate', [0.061, 0.019])
def test_rate_out_of_bounds(rate):
    with pytest.raises(ValueError):
        simplified_year([1_000_000] * 12, [0] * 12, rate=rate)


def test_rate_individual_void():
    # ст. 726 ч. 3: ставка, установленная индивидуально, не действует: 4% x 12 000 000 = 480 000
    assert simplified_year([1_000_000] * 12, [0] * 12, rate=0.02, rate_individual=True)['tax'] == A(480_000)


def test_rate_decision_date_r33():
    # ст. 726 ч. 4: решение до 1 декабря 2025 действует в 2026: 2% x 12 000 000 = 240 000
    inc = [1_000_000] * 12
    assert simplified_year(inc, [0] * 12, rate=0.02, rate_adopted_on=date(2025, 11, 20), year=2026)['tax'] == A(240_000)
    # решение 5 декабря 2025: Р-33 А ('void') не действует, 4%: 480 000; Б ('valid') 240 000
    assert simplified_year(inc, [0] * 12, rate=0.02, rate_adopted_on=date(2025, 12, 5), year=2026)['tax'] == A(480_000)
    assert simplified_year(inc, [0] * 12, rate=0.02, rate_adopted_on=date(2025, 12, 5), year=2026,
                           late_decision='valid')['tax'] == A(240_000)


def test_two_rates():
    # ст. 726 ч. 2, 5: половина дохода по 4%, половина по 2%: 6 000 000 x 4% + 6 000 000 x 2% = 360 000
    r = simplified_year([1_000_000] * 12, [0] * 12, rate_shares=[(0.5, 0.04), (0.5, 0.02)])
    assert r['tax'] == A(360_000)


# --- объект: КФХ, совместная деятельность, доход у источника ---
def test_farm_income_excluded_from_limit():
    # ст. 723 п. 1 ч. 2: из 3 000 000 000 дохода 1 000 000 000 от КФХ-режима в предел не входит: 2 000 000 000 в пределе
    r = simplified_year([250_000_000] * 12, [0] * 12, monthly_farm_income=[1_000_000_000 / 12] * 12)
    assert r['eligible'] and r['tax'] == A(2_000_000_000 * 0.04)
    assert not simplified_year([250_000_000] * 12, [0] * 12)['eligible']


def test_joint_activity_income_excluded():
    # ст. 724 п. 2 последняя часть: 1 тг сверх предела получен по договору о совместной деятельности: режим сохраняется
    inc = [M] * 11 + [M + 1]
    r = simplified_year(inc, [0] * 12, monthly_joint_income=[0] * 11 + [1])
    assert r['eligible'] and r['tax'] == A(103_800_000)


def test_withheld_at_source_excluded_from_base():
    # ст. 722 п. 1, ст. 726 ч. 1: 1 000 000 из 12 000 000, налог с которого удержан у источника: 4% x 11 000 000 = 440 000
    r = simplified_year([1_000_000] * 12, [0] * 12, monthly_withheld_income=[1_000_000] + [0] * 11)
    assert r['tax'] == A(440_000)


# --- Р3.3-3: расходы по доходам работников ---
def test_wage_reading_b():
    # ст. 724 п. 1 ч. 2: 17 300 000 в месяц, порог 103 800 000 превышен в 7-м месяце (121 100 000).
    # А: 4% x 103 800 000 + 4% x (103 800 000 - 6 000 000) = 8 064 000; Б (+100 000 взносов в месяц): 4% x (103 800 000 - 6 600 000) во 2-м полугодии
    inc, w = [17_300_000] * 12, [1_000_000] * 12
    assert simplified_year(inc, w)['tax'] == A(103_800_000 * 0.04 + 97_800_000 * 0.04)
    b = simplified_year(inc, w, wage_reading='B', monthly_employer_contrib=[100_000] * 12)
    assert b['tax'] == A(103_800_000 * 0.04 + 97_200_000 * 0.04)
    with pytest.raises(ValueError):
        simplified_year(inc, w, wage_reading='B')
    with pytest.raises(ValueError):
        simplified_year(inc, w, wage_reading='C')


# --- условия ст. 723 (simplified_conditions) ---
def test_conditions_forbidden_activity():
    # ст. 723 п. 1 пп. 2): вид из запрещённого перечня: режим не применяется
    r = simplified_year([1_000_000] * 12, [0] * 12, forbidden_activity=True)
    assert not r['eligible'] and r['tax'] == 0 and r['general_income'] == A(12_000_000)
    assert simplified_year([1_000_000] * 12, [0] * 12)['eligible']


def test_conditions_art723_p2():
    # ст. 723 п. 2 пп. 5): НКО (юрлицо) не вправе
    assert not simplified_year([1_000_000] * 12, [0] * 12, nonprofit=True)['eligible']


# --- simplified_eligible (ст. 715 п. 1, ст. 723, ст. 840) ---
def test_eligible_default_limit_kept():
    assert simplified_eligible(2_595_000_000) and not simplified_eligible(2_595_000_001)
    assert simplified_eligible(10_000_000)


def test_eligible_nonresident_and_not_ip():
    # ст. 723 п. 1: только резиденты; ст. 715 п. 1: ИП и юрлица
    assert not simplified_eligible(10_000_000, resident=False)
    assert not simplified_eligible(10_000_000, not_entrepreneur=True)


def test_eligible_reading_145():
    # Р3.9-145: ИП-нерезидент, доход 100 000 000: А False, Б True
    assert not simplified_eligible(100_000_000, resident=False, is_ip=True, reading_145='A')
    assert simplified_eligible(100_000_000, resident=False, is_ip=True, reading_145='B')


def test_eligible_transition_840():
    # ст. 840 п. 3: не подал уведомление до 1 марта 2026: общеустановленный порядок
    assert not simplified_eligible(10_000_000, transition_notice_missing=True)


def test_eligible_forbidden_and_p2():
    assert not simplified_eligible(10_000_000, forbidden_activity=True)      # ст. 723 п. 1 пп. 2)
    assert not simplified_eligible(10_000_000, legal_share_over_25=True)     # п. 2 пп. 1)
    assert not simplified_eligible(10_000_000, founder_in_other_regime_entity=True)   # пп. 2)
    assert not simplified_eligible(10_000_000, founder_uses_regime=True)     # пп. 3)
    assert not simplified_eligible(10_000_000, founder_of_regime_entity=True, is_ip=True)   # пп. 4)
    assert not simplified_eligible(10_000_000, nonprofit=True)               # пп. 5)
    assert not simplified_eligible(10_000_000, sez_participant=True)         # пп. 6)


def test_eligible_farm_and_joint_income_outside_limit():
    # ст. 723 п. 1 ч. 2; ст. 724 п. 2 последняя часть, ст. 723 п. 2 пп. 7): 1 тг сверх предела от КФХ-режима или по договору о совместной деятельности
    assert simplified_eligible(2_595_000_001, farm_income=1)
    assert simplified_eligible(2_595_000_001, joint_activity_income=1)
