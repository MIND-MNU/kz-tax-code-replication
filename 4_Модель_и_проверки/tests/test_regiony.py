from nk.analysis.regiony import flat_by_row, yard_rows, simplified_rows


def test_flat_ratio_follows_base_cost():
    f = {r['sb']: r for r in flat_by_row()}
    assert f[60000]['value'] / f[2700]['value'] > 22.2 - 1e-9


def test_yard_capital_vs_other_1500():
    y = {(r['region'][:3], r['area']): r['tax'] for r in yard_rows()}
    assert y[('сто', 1500)] == 0.2 * 1000 + 6 * 500
    assert y[('про', 1500)] == 300.0


def test_simplified_spread_is_threefold():
    s = {r['rate']: r['tax'] for r in simplified_rows()}
    assert abs(s[0.06] / s[0.02] - 3) < 1e-9
