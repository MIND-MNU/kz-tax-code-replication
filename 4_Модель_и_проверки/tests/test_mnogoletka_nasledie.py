from nk.analysis.mnogoletka_nasledie import fam5_inheritance_gift, fam6_pension


def test_fam5_cliff_and_gift():
    r = {x['t_years']: x for x in fam5_inheritance_gift()}
    assert r[1.0]['tax_inherit'] == 300_000.0 and r[1.0]['tax_gift'] == 1_500_000.0
    assert r[1.99]['tax_inherit'] == 626_541.89 and r[2.0]['tax_inherit'] == 0.0 and r[3.0]['tax_gift'] == 0.0
    assert r[1.0]['diff_gift_minus_inherit'] == 1_200_000.0


def test_fam6_pension_entry_and_exit():
    a = fam6_pension(600_000)
    assert a['entry_gain_year'] == 72_000.0 and a['exit_tax'] == 0.0 and a['exit_tax_if_salary_rate'] == 720_000.0
    assert fam6_pension(6_000_000)['entry_gain_year'] == 765_000.0
