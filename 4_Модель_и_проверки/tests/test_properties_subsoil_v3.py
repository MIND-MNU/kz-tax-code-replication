"""В3-12 (11.33, 11.43): свойства оставшихся числовых функций nk/subsoil (АНН, роялти, рентный налог на экспорт, НДПИ на нефть, налог на сверхприбыль).
Каждое: неотрицательность, монотонность, потолок, размер обрыва. Нарушения норм закреплены как нарушения (Н2-4-29, Р2-4-5)."""
from datetime import date
from hypothesis import given, settings, strategies as st

from nk.subsoil import ant, royalty, rent_export, ndpi_hc, excess_profit

prices = st.floats(min_value=0, max_value=400, allow_nan=False)
money = st.floats(min_value=0, max_value=1e12, allow_nan=False)


@settings(max_examples=300, deadline=None)
@given(prices, prices, st.booleans())
def test_ant_rate_monotone_and_capped(p1, p2, cm):
    lo, hi = sorted((p1, p2))
    assert 0 <= ant.rate(lo, cm) <= ant.rate(hi, cm) <= 0.42


@settings(max_examples=200, deadline=None)
@given(prices, st.booleans())
def test_ant_complex_marine_not_above_ordinary(p, cm):
    assert ant.rate(p, True) <= ant.rate(p, False)


@settings(max_examples=300, deadline=None)
@given(money, money, prices)
def test_ant_nonneg_monotone_in_base_and_below_base(b1, b2, p):
    lo, hi = sorted((b1, b2))
    assert 0 <= ant.ant(lo, p) <= ant.ant(hi, p) <= 0.42 * hi + 1e-6


def test_ant_cliff_at_50_usd_is_6pct_of_base_n2_4_29():
    """Обрыв: база 1 000 000 000, цена 50,00 даёт 0, цена 50,01 даёт 60 000 000 (ставка строки ко всей базе)."""
    assert ant.ant(1_000_000_000, 50.0) == 0
    assert round(ant.ant(1_000_000_000, 50.01)) == 60_000_000


@settings(max_examples=300, deadline=None)
@given(st.sampled_from(sorted(royalty.RATES)), money, money)
def test_royalty_nonneg_monotone_and_capped(prod, v1, v2):
    lo, hi = sorted((v1, v2))
    assert 0 <= royalty.royalty(prod, lo) <= royalty.royalty(prod, hi) <= 0.13 * hi + 1e-6
    assert royalty.royalty(prod, hi, 2026) == 0.0


@settings(max_examples=200, deadline=None)
@given(prices, prices)
def test_rent_export_rate_monotone(p1, p2):
    lo, hi = sorted((p1, p2))
    assert 0 <= rent_export.rate_for_price(lo) <= rent_export.rate_for_price(hi) <= 0.32 + 1e-12


@settings(max_examples=200, deadline=None)
@given(st.floats(min_value=0.01, max_value=400, allow_nan=False), st.floats(min_value=0.01, max_value=400, allow_nan=False))
def test_rent_export_variant_b_not_above_a_and_monotone(p1, p2):
    lo, hi = sorted((p1, p2))
    assert rent_export.effective_marginal_rate(lo) <= rent_export.effective_marginal_rate(hi) + 1e-12
    assert rent_export.effective_marginal_rate(hi) <= rent_export.rate_for_price(hi) + 1e-12


def test_rent_export_cliff_at_40_usd_variant_a():
    """Р2-4-5 вариант А: 40,00 даёт 0%, 40,01 даёт 7%; вариант Б непрерывен."""
    v = 1_000_000_000
    assert rent_export.tax(v, 40.0) == 0
    assert round(rent_export.tax(v, 40.01)) == 70_000_000
    assert rent_export.tax(v, 40.01, marginal=True) < 1_000_000


@settings(max_examples=200, deadline=None)
@given(st.floats(min_value=0, max_value=1e9, allow_nan=False), st.floats(min_value=0, max_value=1e9, allow_nan=False))
def test_ndpi_oil_rate_2026_monotone_in_volume_and_bounded(t1, t2):
    lo, hi = sorted((t1, t2))
    assert 0 < ndpi_hc.oil_rate_2026(lo) <= ndpi_hc.oil_rate_2026(hi) <= 0.2


@settings(max_examples=200, deadline=None)
@given(st.floats(min_value=0, max_value=1e9, allow_nan=False), st.floats(min_value=0, max_value=190, allow_nan=False),
       st.floats(min_value=0, max_value=190, allow_nan=False), st.sampled_from(['ceil', 'floor', 'interp']))
def test_ndpi_oil_rate_2027_monotone_in_price_up_to_190(t, p1, p2, mode):
    """Ставка НДПИ на нефть с 2027 года: диапазон 19-67%, не убывает по цене до 190 долларов включительно (выше: обрыв вниз, Н2-4-16)."""
    lo, hi = sorted((p1, p2))
    r_lo, r_hi = ndpi_hc.oil_rate_2027(t, lo, mode), ndpi_hc.oil_rate_2027(t, hi, mode)
    assert 0.19 <= r_lo <= r_hi + 1e-12
    assert r_hi <= 0.67 + 1e-12


def test_ndpi_oil_rate_2027_drops_at_200_in_every_row_n2_4_16():
    """Нарушение монотонности закреплено: в каждой из 10 строк таблицы ст. 778 столбец 200 ниже столбца 190 ровно на 1 пункт."""
    assert len(ndpi_hc.ROWS) == 10
    for lim, row in ndpi_hc.ROWS:
        assert row[-2] - row[-1] == 1
        t = 1 if lim is None else lim
        assert abs(ndpi_hc.oil_rate_2027(t, 190) - ndpi_hc.oil_rate_2027(t, 200) - 0.01) < 1e-12


@settings(max_examples=300, deadline=None)
@given(money, money, st.floats(min_value=0, max_value=1e12, allow_nan=False))
def test_excess_profit_tax_monotone_capped_and_parts_sum(n1, n2, d):
    lo, hi = sorted((n1, n2))
    a, b = excess_profit.tax(lo, d), excess_profit.tax(hi, d)
    assert 0 <= a['tax'] <= b['tax'] + 1e-9 * max(hi, 1)
    assert b['tax'] <= 0.6 * hi + 1e-9 * max(hi, 1)   # допуск относительный: при 1e11 шаг float около 1e-5
    assert abs(sum(b['parts']) - hi) <= 1e-6 * max(hi, 1)
    assert all(x >= -1e-9 for x in b['parts'])


@settings(max_examples=300, deadline=None)
@given(st.floats(min_value=1, max_value=1e12, allow_nan=False), st.floats(min_value=0, max_value=3e12, allow_nan=False), st.floats(min_value=0, max_value=1e6, allow_nan=False))
def test_excess_profit_no_cliff_slope_at_most_60pct(d, n, dn):
    """Ступени применяются к части, поэтому обрыва нет: прирост налога не больше 60% прироста дохода."""
    assert excess_profit.tax(n + dn, d)['tax'] - excess_profit.tax(n, d)['tax'] <= 0.6 * dn + 1e-3


def test_excess_profit_example_from_docstring():
    r = excess_profit.tax(200, 100)
    assert abs(r['tax'] - 92.5) < 1e-9 and abs(r['object'] - 175) < 1e-9
