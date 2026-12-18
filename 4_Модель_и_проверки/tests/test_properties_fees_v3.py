"""11.33 (В3-12): свойства nk/fees/sbory.py (НК ст. 615, 616): монотонность, размер ступеней, согласованность вариантов Р2-8."""
import pytest
from hypothesis import given, settings, strategies as st
from nk.fees import sbory as S

M = S.MRP_2026
CATS = [('M1', {}), ('M1', {'electric': True}), ('N2', {}), ('N3', {'tractor_unit': True})]


@given(st.sampled_from(CATS), st.floats(0, 30), st.floats(0, 30))
@settings(max_examples=300)
def test_first_registration_fee_nondecreasing_in_age(cat, a1, a2):
    c, kw = cat
    lo, hi = sorted((a1, a2))
    for b in ('older_group', 'younger_group'):
        f1 = S.first_registration_fee(c, lo, mrp=M, boundary=b, **kw)
        f2 = S.first_registration_fee(c, hi, mrp=M, boundary=b, **kw)
        assert 0 < f1 <= f2


@given(st.sampled_from(CATS), st.floats(0, 30))
@settings(max_examples=300)
def test_first_registration_variant_a_not_below_b(cat, age):
    c, kw = cat
    assert S.first_registration_fee(c, age, boundary='older_group', **kw) >= S.first_registration_fee(c, age, boundary='younger_group', **kw)


def test_first_registration_cliff_size_m1():
    # Н2-15: легковой M1: до 2 лет 0,25 МРП (1 081,25 тг), старше 2 лет 50 МРП, от 3 лет 500 МРП (2 162 500 тг); скачок в 2000 раз
    assert S.first_registration_fee('M1', 1) == pytest.approx(1081.25)
    assert S.first_registration_fee('M1', 2.01) == pytest.approx(216_250.0)
    assert S.first_registration_fee('M1', 3.01) == pytest.approx(2_162_500.0)
    assert S.first_registration_fee('M1', 3.01) / S.first_registration_fee('M1', 1) == pytest.approx(2000)


@given(st.floats(0, 100), st.floats(0, 100), st.floats(0, 2000))
@settings(max_examples=200)
def test_overweight_fee_monotone_and_ceil(e1, e2, km):
    lo, hi = sorted((e1, e2))
    assert 0 <= S.overweight_fee(lo, km) <= S.overweight_fee(hi, km) + 1e-9
    assert S.overweight_fee(0, km) == 0


def test_overweight_ceil_cliff():
    # ст. 616 п. 3 пп. 1): неполная тонна считается полной: 1,000 т и 1,001 т на 100 км: 2 162,5 и 4 325 тг
    assert S.overweight_fee(1.0, 100) == pytest.approx(2162.5) and S.overweight_fee(1.001, 100) == pytest.approx(4325.0)


@given(st.floats(0.01, 200), st.floats(0.01, 200), st.floats(0, 2000))
@settings(max_examples=200)
def test_axle_fee_monotone_and_variants(p1, p2, km):
    lo, hi = sorted((p1, p2))
    for b in ('younger_group', 'older_group'):
        assert 0 < S.axle_fee(lo, 1, boundary=b) <= S.axle_fee(hi, 1, boundary=b)
    assert S.axle_fee(lo, km, boundary='older_group') >= S.axle_fee(lo, km, boundary='younger_group') - 1e-9
    assert S.axle_fee(lo, km) == pytest.approx(km * S.axle_fee(lo, 1))      # линейность по километрам


def test_axle_fee_cliff_at_20_and_50_percent():
    # 20% -> 20,01%: 6 055 -> 82 175 тг на 100 км (в 13,6 раза); 50% -> 50,01%: 216 250 -> 432 500
    assert S.axle_fee(20, 100) == pytest.approx(S.axle_fee(19.99, 100))
    assert S.axle_fee(20.01, 100) / S.axle_fee(20, 100) > 10
    assert S.axle_fee(50.01, 100) == pytest.approx(2 * S.axle_fee(50, 100))


@given(st.floats(0, 6), st.floats(0, 6), st.floats(0, 500))
@settings(max_examples=200)
def test_dimension_fee_monotone_in_height_and_km(h1, h2, km):
    lo, hi = sorted((h1, h2))
    if hi <= 5.99:
        assert S.dimension_fee(lo, 2.5, 0, km) <= S.dimension_fee(hi, 2.5, 0, km) + 1e-9
    assert S.dimension_fee(lo, 2.5, 0, 2 * km) == pytest.approx(2 * S.dimension_fee(lo, 2.5, 0, km))
