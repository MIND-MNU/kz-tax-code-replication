import pytest
from nk.regimes.core import *
from nk.social.contrib import employer_cost
from nk.ipn.worker import withhold_year
A = pytest.approx


def test_self_employed_ok():
    r = self_employed_month(1000000)           # 1% x 4 вида = 40 000 (СО 1% x min(1 000 000, 595 000) = 5 950)
    assert r['eligible'] and r['opv'] == A(10000) and r['so'] == A(5950) and r['total'] == A(10000 + 10000 + 5950 + 10000)


def test_self_employed_limit():
    assert self_employed_month(1297500)['eligible']            # 300 МРП включительно
    assert not self_employed_month(1297501)['eligible']


def test_simplified_basic():
    # 12 мес. по 10 000 000 = 120 000 000 > 24 000 МРП (103 800 000) на 11-м месяце; зарплат нет: 4% x 120 000 000 = 4 800 000
    r = simplified_year([10e6] * 12, [0] * 12)
    assert r['tax'] == A(4.8e6) and r['trigger_month'] == 11 and r['halves'] == [A(2.4e6), A(2.4e6)]


def test_simplified_wage_deduction():
    # зарплаты 5 000 000 в месяц, вычитаются с 11-го месяца: 2 месяца x 5 000 000 = 10 000 000; (120 - 10) x 4% = 4 400 000
    r = simplified_year([10e6] * 12, [5e6] * 12)
    assert r['tax'] == A(4.4e6)


def test_simplified_no_trigger():
    r = simplified_year([1e6] * 12, [500000] * 12)      # 12 000 000 < 103 800 000: вычета нет, 4% = 480 000
    assert r['tax'] == A(480000) and r['trigger_month'] is None


def test_simplified_limit():
    assert simplified_eligible(2595000000)             # 600 000 x 4325
    assert not simplified_eligible(2595000001)


def test_farm():
    assert farm_regime_tax(100e6) == A(500000)


def test_unified():
    assert unified_payment(300000)['total'] == A(74400)      # 24,8%
    assert unified_payment(300000)['ipn_part'] == A(5431.2)  # 7,3% от ставки: 74 400 x 0,073 (НК ст. 822 п. 2)


def test_unified_vs_standard_wedge_300k():
    std_employer = employer_cost(300000).total                # 48 840
    std_worker_ipn = withhold_year([300000])[0]
    std_wedge = std_employer + std_worker_ipn.opv + std_worker_ipn.vosms + std_worker_ipn.ipn_withheld
    assert std_wedge == A(48840 + 30000 + 6000 + 13425)       # 98 265 за месяц у работодателя и работника вместе
    assert unified_payment(300000)['total'] == A(74400)       # единый платёж ниже: 74 400


def test_unified_split_300k():
    r = unified_payment(300000)
    assert r['withheld_from_worker'] == A(41440.8)       # 55,7% от 74 400: ИПН + ОПВ + ВОСМС (ст. 823 п. 3)
    assert r['employer_own'] == A(32959.2)               # ОПВР + СО + ООСМС (ст. 823 п. 4)
    assert r['net_to_worker'] == A(258559.2)


def test_unified_shares_sum_to_one():
    from nk.regimes.core import UNIFIED_SHARES
    for y, sh in UNIFIED_SHARES.items():
        assert sum(sh.values()) == A(1.0)


def test_unified_exempt_components():
    base = unified_payment(300000)['total']
    r = unified_payment(300000, exempt=('opv', 'opvr', 'so'))                  # пенсионер: нет ОПВ, ОПВР и СО по возрасту
    assert r['rate'] == A(0.248 * (1 - 0.403 - 0.141 - 0.181))
    assert r['total'] == A(300000 * 0.248 * 0.275)
    assert r['ipn_part'] == A(5431.2)                                           # ИПН не снижается
    assert r['total'] < base
    with pytest.raises(ValueError):
        unified_payment(300000, exempt=('ipn',))


def test_unified_agent_and_lock():
    from nk.regimes.core import unified_agent_eligible, unified_choice_locked
    assert unified_agent_eligible(True, simplified_or_farm_regime=True)
    assert unified_agent_eligible(True, agri_cooperative=True)
    assert not unified_agent_eligible(True)
    assert not unified_agent_eligible(False, simplified_or_farm_regime=True)
    assert unified_choice_locked(True) and not unified_choice_locked(False)


def test_unified_payment_vosms_object_is_income():
    """ОСМС ст. 28 п. 5-1: объект ВОСМС в едином платеже доход по ст. 821 НК: доля ВОСМС 8,1% от ставки, без потолка 20 МЗП."""
    r = unified_payment(10_000_000, variant='A')     # было: умолчание 'A'; I11a: умолчание Р-11 'B' (потолок 20 МЗП, ст. 28 п. 5-2): 1 700 000 x 0,248 x 0,081
    assert r['parts']['vosms'] == A(10_000_000 * 0.248 * 0.081, rel=1e-3)
    assert unified_payment(10_000_000)['parts']['vosms'] == A(1_700_000 * 0.248 * 0.081, rel=1e-9)


def test_farm_income_composition():
    """НК ст. 729 п. 1, 3-5: состав дохода КФХ."""
    inc = farm_income(agri_sales=60e6, processed_sales=20e6, budget_funds=5e6, debt_written_off=1e6,
                      gratuitous_property=4e6, charity_part=1e6, excise_part=2e6, adjustments=-3e6, given_away=9e6)
    assert inc == A(84e6)
    assert farm_regime_tax(inc) == A(420000)
    assert farm_income(adjustments=-5) == 0


def test_unified_payment_caps_fork_r11():
    """Р-11: при доходе 5 000 000 в месяц: А) 1 240 000, Б) 927 965, В) 826 781 (пересчёт аудитора)."""
    assert unified_payment(5e6, variant='A')['total'] == A(1_240_000)
    assert unified_payment(5e6)['total'] == A(927_965, abs=1)       # было: умолчание А; I11a: умолчание Б (Соцкодекс ст. 245 п. 5 ч. 3)
    assert unified_payment(5e6, variant='B')['total'] == A(927_965, abs=1)
    assert unified_payment(5e6, variant='C')['total'] == A(826_781, abs=1)
    assert unified_payment(500_000, variant='C')['total'] == A(124_000)      # ниже потолков вариант не меняет


def test_social_support_limit_647_mrp():
    from nk.regimes.core import social_support_split, farm_income
    assert social_support_split(3_000_000) == (2_798_275, 201_725)
    assert farm_income(gratuitous_property=3_000_000, social_support_received=3_000_000) == 201_725


def test_unified_payment_after_2028_keeps_2028_rate():
    from nk.regimes.core import unified_payment
    assert unified_payment(1_000_000, 2029)['rate'] == pytest.approx(unified_payment(1_000_000, 2028)['rate'])
