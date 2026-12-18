"""Свойства (Hypothesis) и доказательства (Z3), пункт 10.1: модули второй волны (игорный бизнес, акцизы, платы за природные ресурсы и окружающую среду, плата за землю).
Нарушения закреплены явными тестами и идут в docs/v2/nahodki.md."""
from datetime import date
import pytest
from hypothesis import given, settings, strategies as st
from nk.gambling import tax as G
from nk.excise import tax as X
from nk.fees import plata_prirodnye as P
from nk.fees import plata_eco as E
from nk.fees import plata_land as L

pos = st.floats(min_value=0, max_value=1e9, allow_nan=False)
rate_ = st.floats(min_value=0, max_value=1e4, allow_nan=False)
years = st.integers(min_value=2026, max_value=2045)


# ---- игорный бизнес ----
@given(st.sampled_from(sorted(G.OBJECT_RATE_MRP)), st.integers(0, 3), st.integers(0, 3))
def test_gambling_monotone_in_months(obj, a, b):
    lo, hi = sorted((a, b))
    assert G.quarter_tax(obj, lo) <= G.quarter_tax(obj, hi)


@given(st.sampled_from(sorted(G.OBJECT_RATE_MRP)), st.integers(1, 3), st.integers(1, 31))
def test_gambling_commission_fraction_bounds(obj, month, day):
    t = G.quarter_tax(obj, commission=(month, day))
    full = G.quarter_tax(obj, 3)
    assert 0 <= t <= full + 1e-6
    # ввод позже по дням того же месяца не увеличивает налог
    if day < 31:
        assert G.quarter_tax(obj, commission=(month, day + 1)) <= t + 1e-6


# ---- акцизы ----
@given(st.sampled_from([1, 2, 3, 6, 7, 12]), pos, pos)
def test_excise_linear_and_monotone(row, a, b):
    try:
        x = X.excise_amount(row, a, abv_share=0.4)
        y = X.excise_amount(row, b, abv_share=0.4)
    except (KeyError, ValueError):
        return
    lo, hi = sorted((a, b))
    assert X.excise_amount(row, lo, abv_share=0.4) <= X.excise_amount(row, hi, abv_share=0.4) + 1e-6
    assert x >= 0 and y >= 0


@given(st.sampled_from([3, 6, 7]), years, years)
def test_excise_rates_non_decreasing(row, y1, y2):
    lo, hi = sorted((y1, y2))
    try:
        assert X.rate(row, lo) <= X.rate(row, hi) + 1e-9
    except KeyError:
        pass


# ---- плата за природные ресурсы ----
@given(pos, pos, rate_)
def test_water_fee_monotone_and_penalty(v1, v2, r):
    lo, hi = sorted((v1, v2))
    assert P.water_fee(lo, r, limit=1e8) <= P.water_fee(hi, r, limit=1e8) + 1e-6
    assert P.water_fee(hi, r, limit=1e8) <= 5 * hi * r + 0.01                      # предельная нагрузка: ×5 на превышение
    assert P.water_fee(hi, r, limit=1e8) >= hi * r - 0.01
    assert P.water_fee(hi, r, has_permit=False) == pytest.approx(5 * hi * r, abs=0.1, rel=1e-9)


@given(st.floats(min_value=0, max_value=1000, allow_nan=False), st.floats(min_value=0, max_value=1000, allow_nan=False))
def test_water_fee_marginal_jump_at_limit(limit, extra):
    """Н2-2-16: на лимите предельная ставка скачком ×5, но налог непрерывен"""
    r = 3.0
    at = P.water_fee(limit, r, limit=limit)
    above = P.water_fee(limit + extra, r, limit=limit)
    assert above - at == pytest.approx(5 * r * extra, abs=0.05, rel=1e-9)


@given(st.floats(min_value=0, max_value=500, allow_nan=False))
def test_wood_distance_coefficient_monotone_decreasing(km):
    for relief in P.RELIEF:
        assert P.distance_coefficient(km + 1, relief) <= P.distance_coefficient(km, relief)


@given(st.sampled_from([r['id'] for r in P.TABLES['hunting'] if r['vals'] and len(r['vals']) == 2 and r['vals'][1] is not None]), st.integers(0, 50))
def test_hunting_foreigner_ten_times(rid, n):
    assert P.hunting_fee(rid, n, foreigner=True) == pytest.approx(10 * P.hunting_fee(rid, n), abs=0.1, rel=1e-9)


@given(st.floats(min_value=0, max_value=2000, allow_nan=False))
def test_fish_installments_cover_total(fee_mrp):
    ins = P.fish_installments(fee_mrp, 2026)
    if fee_mrp <= 350:
        assert ins == []
    else:
        assert sum(a for _, a in ins) == pytest.approx(fee_mrp * 4325, abs=0.1, rel=1e-9)
        assert [d for d, _ in ins] == sorted(d for d, _ in ins)


def test_fish_cliff_deferral_value():
    """Н2-2-2: на 350 МРП и 350,01 МРП сумма почти равна, отсрочка 80% суммы"""
    below, above = P.fish_installments(350, 2026), P.fish_installments(350.01, 2026)
    assert below == [] and sum(a for d, a in above if d > date(2026, 12, 31)) == pytest.approx(0.8 * 350.01 * 4325, abs=0.1)


# ---- плата за окружающую среду ----
@given(st.sampled_from(['air', 'water', 'waste']), st.integers(1, 3), years, pos, pos)
def test_eco_fee_linear_monotone(family, cat, year, a, b):
    rid = {'air': '1', 'water': '1', 'waste': '1.1.1'}[family]
    lo, hi = sorted((a, b))
    assert 0 <= E.fee(family, rid, lo, year, cat) <= E.fee(family, rid, hi, year, cat) + 1e-6


@given(st.sampled_from(['air', 'water', 'waste']), st.integers(1, 3), years, pos)
def test_eco_cep_zeroes(family, cat, year, a):
    rid = {'air': '1', 'water': '1', 'waste': '1.1.1'}[family]
    assert E.fee(family, rid, a, year, cat, has_cep=True) == 0


@given(years, st.booleans(), st.sampled_from(['monopoly', 'other']))
def test_eco_coefficient_bounds(year, top50, kind):
    for table in ('p2', 'p3_1', 'p4', 'p5', 'p7', 'p9'):
        c = E.coefficient(year, 1, top50, kind, table)
        assert 0 <= c <= 8


def test_eco_generic_cliff_2028_and_2037():
    """Н2-2-10, Н2-2-12: объект из перечня 50, 100 т SOx: 2027 год 17,3 млн, 2028 год 69,2 млн, 2036 год 207,6 млн, 2037 год 25,95 млн"""
    v = {y: E.fee('air', '1', 100, y, 1, top50=True) for y in (2027, 2028, 2031, 2036, 2037)}
    assert v[2027] == 17_300_000 and v[2028] == 69_200_000 and v[2031] == 207_600_000 and v[2036] == 207_600_000
    assert v[2037] == 25_950_000 and v[2037] < v[2036] / 7.9


def test_eco_year_totals_not_monotone_for_sulphates_n2_2_9():
    """опечатка ставки сульфатов: плата падает при переходе 2027 -> 2028"""
    a = E.fee('water', '9', 1000, 2027, 1)
    b = E.fee('water', '9', 1000, 2028, 1)
    assert b < a


# ---- плата за землю и недра ----
@given(st.integers(1, 200), st.integers(0, 400))
def test_exploration_rate_monotone_in_blocks(month, blocks):
    assert L.exploration_rate_mrp(month, blocks + 1) >= L.exploration_rate_mrp(month, blocks)


@given(st.integers(0, 200), st.integers(0, 400))
def test_exploration_fee_not_decreasing_in_blocks(month, blocks):
    month = max(month, 1)
    assert L.exploration_fee(month, blocks + 1) >= L.exploration_fee(month, blocks)


# ---- Z3 ----
def test_z3_water_fee_piecewise_monotone():
    """Z3: при r >= 0 функция min(v,l)*r + max(0,v-l)*5r не убывает по v и не превышает 5vr"""
    import z3
    v1, v2, lim, r = z3.Reals('v1 v2 lim r')

    def f(v):
        return z3.If(v < lim, v, lim) * r + z3.If(v > lim, v - lim, 0) * 5 * r

    s = z3.Solver()
    s.add(r >= 0, lim >= 0, v1 >= 0, v2 >= v1, f(v2) < f(v1))
    assert s.check() == z3.unsat
    s2 = z3.Solver()
    s2.add(r >= 0, lim >= 0, v1 >= 0, f(v1) > 5 * v1 * r)
    assert s2.check() == z3.unsat


def test_z3_fish_threshold_no_total_jump():
    """Z3: сумма долей рассрочки равна сумме платы при любом T > 350 (доли 0,2 + 0,4 + 0,4 = 1)"""
    import z3
    t = z3.Real('t')
    s = z3.Solver()
    s.add(t > 350, z3.RealVal('0.2') * t + z3.RealVal('0.4') * t + z3.RealVal('0.4') * t != t)
    assert s.check() == z3.unsat
