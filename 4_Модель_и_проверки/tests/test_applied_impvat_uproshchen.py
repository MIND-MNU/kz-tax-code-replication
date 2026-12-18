from nk.applied.impvat import uproshchen as u


def _e(v, mon, zr, share, notice=True, conf=True):
    return u.eligible(mon, zr, share, notice, conf, variant=v)


def test_both_conditions_met_is_eligible_in_both_readings():
    for v in ('A', 'B'):
        r = _e(v, True, True, 0.6)
        assert r['eligible'] and r['working_days'] == 15


def test_monitoring_with_small_share_differs_by_reading():
    assert _e('A', True, True, 0.1)['eligible'] is False
    assert _e('B', True, True, 0.1)['eligible'] is True


def test_large_share_without_monitoring_differs_by_reading():
    assert _e('A', False, True, 0.6)['eligible'] is False
    assert _e('B', False, True, 0.6)['eligible'] is True


def test_no_zero_rate_turnover_excluded_in_both():
    for v in ('A', 'B'):
        assert _e(v, True, False, 0.0)['eligible'] is False


def test_notice_or_no_check_blocks_in_both():
    for v in ('A', 'B'):
        assert _e(v, True, True, 0.6, notice=False)['eligible'] is False
        assert _e(v, True, True, 0.6, conf=False)['eligible'] is False


def test_bad_variant_rejected():
    import pytest
    with pytest.raises(ValueError):
        _e('C', True, True, 0.6)
