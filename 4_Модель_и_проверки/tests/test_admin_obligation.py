

def test_limitation_end_special():
    from datetime import date
    from nk.admin.obligation import limitation_end_special as f
    assert f('agreement', date(2030, 12, 31)) == date(2035, 12, 31)
    assert f('agreement', date(2028, 6, 15), other_termination=True) == date(2033, 12, 31)
    assert f('invest_deduction', date(2026, 3, 1)) == date(2031, 3, 1)
    assert f('subsoil_contract', date(2040, 5, 1)) == date(2045, 5, 1)
