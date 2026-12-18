import pytest
from nk.regimes.core import farm_other_activity_tax, farm_adjustment_carryback, farm_regime_tax


def test_farm_other_activity_715_p2():
    r = farm_other_activity_tax(50_000_000, 10_000_000)
    assert r['farm_tax'] == pytest.approx(250_000) and r['other_tax'] == pytest.approx(400_000) and r['total'] == pytest.approx(650_000)
    assert farm_other_activity_tax(50_000_000, 10_000_000, 'general')['other_tax'] is None
    assert not farm_other_activity_tax(50_000_000, 3_000_000_000)['eligible']


def test_farm_adjustment_carryback_729_p5():
    after, back = farm_adjustment_carryback(0, -2_000_000)
    assert (after, back) == (0.0, 2_000_000)
    assert farm_regime_tax(back) == pytest.approx(10_000)
    assert farm_adjustment_carryback(5_000_000, -2_000_000) == (3_000_000, 0.0)


def test_a62_conditions_and_rate():
    assert not farm_other_activity_tax(50_000_000, 10_000_000, forbidden_activity=True)['eligible']
    assert not farm_other_activity_tax(50_000_000, 10_000_000, nonprofit=True)['eligible']
    assert farm_other_activity_tax(50_000_000, 10_000_000, rate=0.06)['other_tax'] == 600_000
