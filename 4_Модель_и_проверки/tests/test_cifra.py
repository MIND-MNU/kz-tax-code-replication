from nk.analysis.cifra import breakeven, run


def test_breakeven_formula():
    b = breakeven(326_791.5, 0.10)
    assert round(b['cap_tg'], 1) == 32679.2
    assert round(b['esf_low']) == 775 and round(b['esf_high']) == 258


def test_run_rows():
    r = run()
    assert len(r) == 12 and set(r.type) == {'self_employed', 'farm'}


def test_esf_time_range():
    from nk.analysis.cifra import esf_time_range
    r = esf_time_range()
    assert len(r) == 9 and (r.n == 657).all()
    assert r.max_ratio.max() < 0.033 and (r.share_above_10pct == 0).all()
    assert abs(r.loc[4, 'median_cost_tg'] - 9009.0) < 1
