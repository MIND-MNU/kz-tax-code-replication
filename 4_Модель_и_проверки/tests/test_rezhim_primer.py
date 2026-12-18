from nk.analysis.rezhim_primer import compare, breakeven_profit


def test_primer_numbers():
    a = compare(100e6, 10e6, 20e6)
    assert a['simplified'] == 4e6 and a['kpn'] == 2e6 and round(a['sn']) == 1056000 and round(a['vat']) == 4800000
    b = compare(100e6, 25e6, 20e6)
    assert round(b['oyr_own']) == 6056000 and round(b['oyr_with_vat']) == 13256000


def test_breakeven_and_sign_flip():
    assert round(breakeven_profit(20e6, 0.04, 100e6)) == 14720000
    assert compare(100e6, 14.72e6 - 1e5, 20e6)['oyr_own'] < 4e6 < compare(100e6, 14.72e6 + 1e5, 20e6)['oyr_own']
