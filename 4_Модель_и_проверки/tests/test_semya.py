from nk.analysis.semya import exemption_benefit, one_vs_two_earners, disability_deduction_value, run


def test_exemption_benefit_grows_with_value():
    b = [exemption_benefit(v)['benefit'] for v in (4.325e6, 15e6, 100e6, 500e6)]
    assert b == sorted(b) and b[0] == 2925.0 and b[-1] == 86500.0


def test_one_earner_pays_more_at_low_income_less_at_high():
    assert one_vs_two_earners(6e6)['diff_total'] > 100_000
    assert one_vs_two_earners(150e6)['diff_total'] < -5_000_000


def test_disability_deduction_unusable_for_low_wage():
    assert disability_deduction_value(85_000) == 0
    assert disability_deduction_value(600_000) == 381465.0


def test_run_writes_table():
    assert len(run()) == 7 * 3 + 8 + 6 + 1   # 3 прочтения Р2-14 (А, Б, В)
