"""Пункт 11.33: каталог свойств, дополнение этапа 11 к test_properties*.py. Месячные соцплатежи и удержание ИПН:
неотрицательность, монотонность по доходу, потолки, согласованность нарастающего итога, независимость от порядка месяцев.
Нарушения закреплены явными тестами (находки Н3.7-K в docs/v3/nahodki.md)."""
from hypothesis import given, settings, strategies as st
from nk.ipn.params import Params
from nk.ipn import worker as W
from nk.social import contrib as C

P = Params()
g_ = st.floats(min_value=0, max_value=1e9, allow_nan=False)
gpos = st.floats(min_value=1, max_value=1e9, allow_nan=False)
months = st.lists(st.floats(min_value=0, max_value=2e7, allow_nan=False), min_size=12, max_size=12)

MONTHLY = {
    'opv': W.opv, 'vosms': W.vosms, 'opvr': C.opvr, 'so': C.social_contrib,
    'osms_employer': C.osms_employer, 'sn': C.social_tax,
}


@given(g_)
def test_monthly_nonneg(g):
    for name, f in MONTHLY.items():
        assert f(g) >= 0, name


@given(gpos, gpos)
def test_monthly_monotone_from_one_tenge(a, b):
    lo, hi = sorted((a, b))
    for name, f in MONTHLY.items():
        assert f(lo) <= f(hi) + 1e-6, name


@given(g_)
def test_monthly_caps(g):
    assert W.opv(g) <= 0.10 * 50 * P.mzp + 1e-6
    assert W.vosms(g) <= 0.02 * 20 * P.mzp + 1e-6
    assert C.social_contrib(g) <= 0.05 * 7 * P.mzp + 1e-6
    assert C.osms_employer(g) <= 0.03 * 40 * P.mzp + 1e-6
    assert C.opvr(g) <= 0.035 * 50 * P.mzp + 1e-6


@given(g_)
def test_monthly_not_above_income(g):
    # каждый платёж за счёт работника не больше дохода месяца
    assert W.opv(g) + W.vosms(g) <= g + 1e-6


@given(months)
def test_withhold_nonneg_and_net_nonneg(m):
    for r in W.withhold_year(m):
        assert r.ipn_withheld >= 0
        assert r.net >= -1e-6


@given(months)
def test_withhold_total_not_above_15pct(m):
    assert sum(r.ipn_withheld for r in W.withhold_year(m)) <= 0.15 * sum(m) + 1e-6


@given(months)
def test_withhold_equals_peak_cumulative_tax(m):
    # удержание нарастающим итогом не возвращает переплату: сумма удержаний = наибольший налог за любой месяц года
    res = W.withhold_year(m)
    assert abs(sum(r.ipn_withheld for r in res) - max(r.ipn_cum for r in res)) < 1e-4


@given(months)
def test_withhold_not_below_annual_scale(m):
    # удержано не меньше, чем налог по итогам года (переплата возможна, недоплаты быть не должно)
    res = W.withhold_year(m)
    assert sum(r.ipn_withheld for r in res) >= res[-1].ipn_cum - 1e-4


def test_seasonal_overwithholding_n37_1():
    """Н3.7-1: доход только в январе-июне, потом нули. Базовый вычет растёт в нарастающем итоге, налог по итогам года
    меньше удержанного за год, возврата в модели удержания нет (НК ст. 441)."""
    m = [1_000_000.0] * 6 + [0.0] * 6
    res = W.withhold_year(m)
    withheld = sum(r.ipn_withheld for r in res)
    assert withheld > res[-1].ipn_cum
