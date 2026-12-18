"""11.33 (В3-12): свойства nk/regimes/core.py: самозанятые, упрощёнка, единый платёж (варианты Р-11)."""
import pytest
from hypothesis import given, settings, strategies as st
from nk.regimes import core as C

M = 4325


@given(st.floats(0, 300 * M))
@settings(max_examples=200)
def test_self_employed_total_bounded(inc):
    d = C.self_employed_month(inc)
    assert d['eligible'] and d['ipn'] == 0 and 0 <= d['total'] <= 0.04 * inc + 1e-6       # взносы: ОПВ, ОПВР, СО, ОСМС по 1%


def test_self_employed_cliff_at_300_mrp():
    # НК ст. 718 п. 2 пп. 3): доход месяца 1 297 500 (300 МРП) в режиме, +1 тг: режим недоступен
    lim = 300 * M
    assert C.self_employed_month(lim)['eligible'] and C.self_employed_month(lim)['total'] == pytest.approx(44_875.0)
    assert not C.self_employed_month(lim + 1)['eligible']


@given(st.lists(st.floats(0, 3e7), min_size=12, max_size=12), st.lists(st.floats(0, 1e7), min_size=12, max_size=12))
@settings(max_examples=200)
def test_simplified_year_bounds(inc, wag):
    d = C.simplified_year(inc, wag)
    assert 0 <= d['tax'] <= 0.04 * sum(inc) + 1e-6
    assert d['tax'] == pytest.approx(sum(d['halves']))


def test_simplified_cliff_at_24000_mrp_negative_jump():
    # НК ст. 724 п. 1 ч. 2 (Н3.2-12): оборот ровно 24 000 МРП, оплата труда 36 744 232: +1 тг дохода уменьшает налог (вычет с 12-го месяца)
    m = [24_000 * M / 12] * 12
    w = [36_744_232 / 12] * 12
    t0 = C.simplified_year(m, w)['tax']
    m1 = [(24_000 * M + 1) / 12] * 12
    t1 = C.simplified_year(m1, w)['tax']
    assert t0 == pytest.approx(4_152_000.0) and t1 < t0
    assert t0 - t1 == pytest.approx(122_480.73, abs=0.1)


@given(st.floats(0, 1e9), st.sampled_from([2026, 2027, 2028]))
@settings(max_examples=200)
def test_unified_payment_variants_ordered(g, y):
    a, b, c = (C.unified_payment(g, y, variant=v)['total'] for v in 'ABC')
    # было: c <= b при любом доходе; по норме вариант В берёт и нижний предел ОПВР 1 МЗП (Соцкодекс ст. 251 п. 2 ч. 2), поэтому при доходе
    # ниже 1 МЗП В может быть больше Б; порядок «потолки только уменьшают» проверяется от 1 МЗП
    assert 0 <= b + 1e-6 <= a + 2e-6
    if g >= 85000:
        assert 0 <= c <= b + 1e-6
    assert a == pytest.approx(g * C.UNIFIED_RATE[y] * sum(C.UNIFIED_SHARES[y].values()), rel=1e-9, abs=1e-6)


@given(st.floats(0, 1e8), st.floats(0, 1e8))
@settings(max_examples=200)
def test_unified_payment_monotone_additive_variant_a(g1, g2):
    t = lambda g: C.unified_payment(g, variant='A')['total']     # было: умолчание 'A' (I11a: умолчание 'B', потолки ломают аддитивность)
    assert t(g1 + g2) == pytest.approx(t(g1) + t(g2), rel=1e-9, abs=1e-6)
    if g1 <= g2:
        assert t(g1) <= t(g2) + 1e-9


@given(st.floats(1e5, 1e9), st.sets(st.sampled_from(['opv', 'opvr', 'so', 'vosms', 'oosms'])))
@settings(max_examples=100)
def test_unified_payment_exempt_never_raises(g, ex):
    assert C.unified_payment(g, exempt=tuple(ex))['total'] <= C.unified_payment(g)['total'] + 1e-6
