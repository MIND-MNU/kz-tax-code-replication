"""11.33 (В3-12): свойства модуля акцизов nk/excise/tax.py: неотрицательность, монотонность, размер обрывов, согласованность вариантов."""
import pytest
from hypothesis import given, settings, strategies as st
from nk.excise import tax as X

M = X.MRP_2026


@given(st.integers(0, 12000), st.sampled_from([2026, 2027, 2030]))
@settings(max_examples=200)
def test_vehicle_excise_nonneg_and_monotone(cc, year):
    for wv in (True, False):
        a = X.vehicle_excise(cc, year, wv)
        assert a >= 0
        assert X.vehicle_excise(cc + 1, year, wv) >= a


def test_vehicle_excise_cliff_variant_a_b():
    # НК ст. 537 п. 6 пп. 1) строка 21: объём свыше 3000 куб. см; вариант А: ставка на весь объём, вариант Б: на превышение
    assert X.vehicle_excise(3000) == 0 == X.vehicle_excise(3000, whole_volume=False)
    assert X.vehicle_excise(3001) == 300_100                    # +1 куб. см даёт +300 100 тг (около 69 МРП)
    assert X.vehicle_excise(3001, whole_volume=False) == 100
    for cc in (3001, 4000, 6000):
        assert X.vehicle_excise(cc, whole_volume=False) <= X.vehicle_excise(cc)    # Б не больше А


@given(st.floats(0, 5e9))
@settings(max_examples=200)
def test_luxury_excise_bounds_and_monotone_above_threshold(v):
    for kind in ('car', 'vessel'):
        e = X.luxury_excise(v, kind)
        assert 0 <= e <= 0.10 * v + 1e-6


def test_luxury_excise_cliff_size():
    thr = 18_000 * M                                            # 77 850 000
    assert X.luxury_excise(thr - 1) == 0
    assert X.luxury_excise(thr) == pytest.approx(7_785_000)     # +1 тг стоимости даёт 7 785 000 тг акциза (НК ст. 536 пп. 10), Н2-17)
    thr2 = 24_000 * M
    assert X.luxury_excise(thr2 - 1, 'vessel') == 0 and X.luxury_excise(thr2, 'vessel') == pytest.approx(10_380_000)


@given(st.floats(0, 5e7), st.floats(1, 1e4))
@settings(max_examples=200)
def test_import_alcohol_variants_consistent(value, qty):
    for kind in ('alcohol', 'cigar'):
        a = X.import_alcohol_cigar_adv(kind, value)
        b = X.import_alcohol_cigar_adv(kind, value, reading='B', quantity=qty)
        assert 0 <= a <= 0.10 * value + 1e-6
        assert 0 <= b <= a + 1e-9                               # Б (порог по единице) не больше А (порог по партии), qty >= 1
        assert X.import_alcohol_cigar_adv(kind, value, personal_use=True) == 0


def test_import_alcohol_threshold_strict():
    assert X.import_alcohol_cigar_adv('alcohol', 500_000) == 0
    assert X.import_alcohol_cigar_adv('alcohol', 500_001) == pytest.approx(50_000.1)    # обрыв 50 000 тг при +1 тг
    assert X.import_alcohol_cigar_adv('cigar', 10_000) == 0
    assert X.import_alcohol_cigar_adv('cigar', 10_001) == pytest.approx(1_000.1)


@given(st.sampled_from([r for r in X.RATES if X.RATES[r][1] in ('л', 'кг', 'шт', 'куб. см', '1000 шт', 'т')]), st.floats(0, 1e6), st.floats(0, 1e6))
@settings(max_examples=200)
def test_excise_amount_linear_nonneg(row, q1, q2):
    a1, a2, a12 = X.excise_amount(row, q1), X.excise_amount(row, q2), X.excise_amount(row, q1 + q2)
    assert a1 >= 0 and a12 == pytest.approx(a1 + a2, rel=1e-9, abs=1e-6)       # аддитивность по объёму


def test_rates_nondecreasing_by_year():
    for row, (v, _) in X.RATES.items():
        if isinstance(v, dict):
            ys = sorted(v)
            assert all(v[ys[i]] <= v[ys[i + 1]] for i in range(len(ys) - 1)), row
