"""Тесты НК ст. 325-327."""
import pytest
from nk.kpn2 import digital as g


def test_325():
    assert g.mining_income(10, 5_000_000) == 50_000_000 and g.mining_income(-1, 5) == 0
    assert g.pool_or_exchange_income(3, 2_000_000) == 6_000_000


def test_326_periods_and_values():
    assert g.gain_recognition_period('sale', sale_period=2026) == 2026
    assert g.gain_recognition_period('charter_contribution', contribution_period=2027) == 2027
    assert g.gain_recognition_period('reorg_merge_accession_split', liquidation_report_period=2028) == 2028
    assert g.gain_recognition_period('reorg_spin_off', division_balance_approved_period=2029) == 2029
    with pytest.raises(ValueError):
        g.gain_recognition_period('x')
    assert g.contribution_value(900, 800) == 800 and g.contribution_value(700, 800) == 700
    assert g.initial_cost(1000, 200) == 1200 and g.initial_cost(1000, 200, 50) == 1150 and g.initial_cost(1000, 20, 50) == 1000
    assert g.disposal_difference('sale', 1500, 1200) == 300 and g.disposal_difference('charter_contribution', 800, 1000) == -200
    with pytest.raises(ValueError):
        g.disposal_difference('x', 1, 1)


def test_326_losses():
    assert g.period_gain_and_loss([300, -100]) == {'gain': 200, 'loss_new': 0.0, 'loss_left': 0.0}
    assert g.period_gain_and_loss([100, -300]) == {'gain': 0.0, 'loss_new': 200, 'loss_left': 0.0}
    assert g.period_gain_and_loss([300], loss_carried=120) == {'gain': 180, 'loss_new': 0.0, 'loss_left': 0.0}
    assert g.period_gain_and_loss([100], loss_carried=120) == {'gain': 0.0, 'loss_new': 0.0, 'loss_left': 20}
    assert g.miner_uses_art326(False) and not g.miner_uses_art326(True)


def test_327():
    assert g.pool_services_deductible(1000) == 0


def test_dated_losses_limitation():
    r = g.period_gain_with_dated_losses([1_000_000], 2031, {2026: 1_000_000})
    assert r['gain'] == 1_000_000 and r['expired'] == {2026: 1_000_000} and r['losses_left'] == {}
    r2 = g.period_gain_with_dated_losses([1_000_000], 2031, {2026: 1_000_000}, large_or_special=True)
    assert r2['gain'] == 0 and r2['expired'] == {}
    r3 = g.period_gain_with_dated_losses([700_000], 2028, {2026: 500_000, 2027: 400_000})
    assert r3['gain'] == 0 and r3['losses_left'] == {2027: 200_000}
    r4 = g.period_gain_with_dated_losses([-100_000, 40_000], 2027, {})
    assert r4['loss_new'] == 60_000 and r4['losses_left'] == {2027: 60_000}
