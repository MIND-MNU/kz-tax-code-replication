"""Свойства (Hypothesis). Нарушения норм не прячутся: они закреплены явными тестами «норма даёт обрыв» и описаны в docs/nahodki.md."""
import pytest
from hypothesis import given, settings, strategies as st
from nk.ipn.worker import ipn_scale, withhold_year
from nk.ipn.other import ipn_dividends, ipn_ip_general
from nk.regimes.core import simplified_year, self_employed_month
from nk.total import worker
from nk.social.contrib import employer_cost, social_tax

money = st.floats(min_value=0, max_value=5e9, allow_nan=False)


@given(money, money)
def test_scale_monotone_and_sublinear(a, b):
    lo, hi = sorted((a, b))
    assert ipn_scale(lo) <= ipn_scale(hi) + 1e-6
    assert ipn_scale(hi) - ipn_scale(lo) <= 0.15 * (hi - lo) + 1e-6     # предельная ставка не выше 15%


@given(money, money)
def test_div_ip_scales_monotone(a, b):
    lo, hi = sorted((a, b))
    assert ipn_dividends(lo) <= ipn_dividends(hi) + 1e-6
    assert ipn_ip_general(lo) <= ipn_ip_general(hi) + 1e-6


@given(st.floats(min_value=85000, max_value=3e7), st.floats(min_value=0, max_value=1e6))
@settings(max_examples=200)
def test_worker_net_monotone(g, d):
    n1 = worker(g, months=1)['net_to_person']
    n2 = worker(g + d, months=1)['net_to_person']
    assert n2 >= n1 - 1e-6


@given(st.floats(min_value=85000, max_value=3e7), st.floats(min_value=1, max_value=1e6))
def test_total_marginal_below_100(g, d):
    t1 = worker(g, months=12)['total']
    t2 = worker(g + d, months=12)['total']
    assert (t2 - t1) / (12 * d) <= 1.0


@given(st.floats(min_value=0, max_value=1297500))
def test_self_employed_rate_at_most_4pct(inc):
    r = self_employed_month(inc)
    assert r['eligible'] and r['total'] <= 0.04 * inc + 1e-6


def test_simplified_wage_deduction_cliff():
    """Норма даёт обрыв: НК ст. 724 п. 1 абз. 2. Налог падает при росте дохода на 12 тг."""
    below = simplified_year([8650000] * 12, [3e6] * 12)
    above = simplified_year([8650001] * 12, [3e6] * 12)
    assert above['trigger_month'] == 12 and below['trigger_month'] is None
    assert above['tax'] < below['tax']
    assert below['tax'] - above['tax'] == pytest.approx(120000 - 0.04 * 12, rel=1e-3)


def test_social_tax_floor_cliff():
    """СН: от 1 тг до 14 МРП (60 550) объект принимается за 14 МРП: налог не зависит от дохода ниже порога (ст. 556 п. 3)."""
    assert social_tax(1000) == pytest.approx(social_tax(60000)) == pytest.approx(0.06 * 60550)
