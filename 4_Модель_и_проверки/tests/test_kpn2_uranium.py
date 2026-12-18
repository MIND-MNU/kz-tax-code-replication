"""Тесты НК ст. 316."""
import pytest
from nk.kpn2 import uranium as u


def test_316_group():
    for k in u.ASSET_KINDS:
        assert u.asset_in_group(k, True)
    assert len(u.ASSET_KINDS) == 18
    assert not u.asset_in_group('wells', True) and not u.asset_in_group(u.ASSET_KINDS[0], False) and not u.asset_in_group(u.ASSET_KINDS[0], True, False)
    assert u.group_cost_included(100, 20) == 120 and u.group_cost_included(100, 20, 90) == 90


def test_316_amortization():
    assert u.amortization(1000, 200, 0, 500, 100, 0, 60) == pytest.approx(120)
    assert u.amortization(1000, 200, 0, 500, 100, 0, 60, book_amortization=100) == 100
    assert u.amortization(1000, 200, 100, 500, 100, 50, 65) == pytest.approx(1300 * 65 / 650)
    assert u.amortization(1000, 0, 0, 0, 0, 0, 60) == 0


def test_316_2026():
    assert u.opening_group_cost_2026(500) == 500 and u.opening_group_cost_2026(-1) == 0
    assert u.c2_2026(300, 80) == 220 and u.c2_2026(300, 400) == 0
    assert u.v2_2026(120, 20) == 100 and u.v2_2026(0, 0, new_blocks_started=70, reserves_on_blocks_included_before_2026=30) == 100


def test_316_roll():
    assert u.group_cost_end(1000, 200, 50, 30, 120) == 1160
    assert u.reserves_end(500, 100, 20, 60) == 560
    assert u.reserves_end(500, 100, 0, 60, written_off_block_reserves=40) == 500
    assert u.contract_end_deduction(700, True, True) == 700 and u.contract_end_deduction(700, True, False) == 0 and u.contract_end_deduction(700, False, True) == 0
    assert u.acquired_group_value('purchase', 300, 999) == 300 and u.acquired_group_value('contribution', 300, 999) == 999
    with pytest.raises(ValueError):
        u.acquired_group_value('x')


def test_v2_2026_reading():
    # Р2-3-14: новые блоки с добычей 100, до 2026 года 30, прошлые без начала добычи 20
    assert u.v2_2026(130, 20, reading='A') == 110 and u.v2_2026(100, 20, reading='A') == 80
    assert u.v2_2026(100, 20, new_blocks_started=100, reserves_on_blocks_included_before_2026=30, reading='B') == 130

