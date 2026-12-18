"""В3-35: упрощёнка с несколькими ставками, уменьшение на расходы на оплату труда: пример аудита, оба варианта Р3.7-1."""
from nk.regimes.core import simplified_year
from nk.regimes.simplified_multirate import simplified_multi_rate, wage_reduction_from_trigger

PARTS = [(60_000_000, 0.06), (60_000_000, 0.02)]


def test_example_without_reduction():
    assert round(simplified_multi_rate(PARTS, 0)['tax']) == 4_800_000


def test_variant_a_form_proportional():
    assert round(simplified_multi_rate(PARTS, 1_000_000, 'A')['tax']) == 4_760_000


def test_variant_b_by_workplace_spread_40000():
    hi = round(simplified_multi_rate(PARTS, 1_000_000, 'B', [1, 0])['tax'])
    lo = round(simplified_multi_rate(PARTS, 1_000_000, 'B', [0, 1])['tax'])
    assert (hi, lo) == (4_740_000, 4_780_000) and lo - hi == 40_000


def test_single_rate_matches_simplified_year_above_trigger():
    inc, wag = [10_000_000] * 12, [200_000] * 12
    red = wage_reduction_from_trigger(inc, wag)
    assert red == 400_000
    assert round(simplified_multi_rate([(sum(inc), 0.04)], red)['tax']) == round(simplified_year(inc, wag)['tax']) == 4_784_000


def test_reduction_zero_below_trigger():
    inc, wag = [8_000_000] * 12, [200_000] * 12
    assert wage_reduction_from_trigger(inc, wag) == 0.0
    assert round(simplified_year(inc, wag)['tax']) == round(simplified_multi_rate([(sum(inc), 0.04)], 0)['tax']) == 3_840_000


def test_reduction_not_below_zero_base():
    assert simplified_multi_rate([(1_000, 0.06)], 5_000)['tax'] == 0.0
