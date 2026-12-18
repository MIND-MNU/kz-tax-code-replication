"""11.33 (В3-12): свойства nk/gambling/tax.py (НК ст. 607, 609)."""
import pytest
from hypothesis import given, settings, strategies as st
from nk.gambling import tax as G


@given(st.sampled_from(sorted(G.OBJECT_RATE_MRP)), st.floats(1, 1e5), st.floats(1, 1e5))
@settings(max_examples=200)
def test_monthly_tax_positive_linear_in_mrp(obj, m1, m2):
    a, b, c = G.monthly_tax(obj, m1), G.monthly_tax(obj, m2), G.monthly_tax(obj, m1 + m2)
    assert a > 0 and c == pytest.approx(a + b, rel=1e-9)
    assert (m1 <= m2) == (a <= b) or a == pytest.approx(b)


def test_every_object_has_activity_and_payer():
    assert set(G.OBJECT_RATE_MRP) == set(G.OBJECT_ACTIVITY)
    for obj, act in G.OBJECT_ACTIVITY.items():
        assert G.is_payer(True, act) and not G.is_payer(False, act)


@given(st.integers(1, 31))
def test_month_fraction_monotone_and_values(day):
    c, r = G.month_fraction(day, 'commissioned'), G.month_fraction(day, 'retired')
    assert c in (0.5, 1.0) and r in (0.5, 1.0)
    if day < 31:
        assert G.month_fraction(day + 1, 'commissioned') <= c      # позже ввод: доля не растёт
        assert G.month_fraction(day + 1, 'retired') >= r           # позже выбытие: доля не убывает


def test_month_fraction_cliff_size_at_day_15_16():
    # ст. 609 п. 2: обрыв половины месячной ставки на границе 15/16 числа; игровой стол 1 660 МРП = 7 179 500 тг в месяц
    t = G.monthly_tax('game_table')
    assert t == 1660 * 4325
    assert t * (G.month_fraction(15, 'commissioned') - G.month_fraction(16, 'commissioned')) == pytest.approx(t / 2)
    assert t * (G.month_fraction(16, 'retired') - G.month_fraction(15, 'retired')) == pytest.approx(t / 2)


@given(st.integers(1, 3), st.integers(1, 31), st.integers(1, 3), st.integers(1, 31))
@settings(max_examples=300)
def test_quarter_tax_bounds_and_same_month(cm, cd, rm, rd):
    if (rm, rd) < (cm, cd):
        return
    t = G.monthly_tax('slot_machine')
    q = G.quarter_tax('slot_machine', commission=(cm, cd), retirement=(rm, rd))
    assert 0 < q <= 3 * t + 0.01
    if cm == rm:
        assert q <= t + 0.01                                          # ввод и выбытие в одном месяце: не больше месячной ставки (Н2-12)
    # позднее выбытие не уменьшает налог
    if (rm, rd) < (3, 31):
        later = (rm, rd + 1) if rd < 31 else (rm + 1, 1)
        if later[0] <= 3:
            assert G.quarter_tax('slot_machine', commission=(cm, cd), retirement=later) >= q - 0.01
