from nk.analysis import formy


def test_v3_59_fx_rate_270_09_form_vs_law():
    f = formy.fx_income_ipn(10_000, 500, 500, 470, 'form_270_09')
    l = formy.fx_income_ipn(10_000, 500, 500, 470, 'law_270_09')
    assert f["ipn"] == 500_000 and l["ipn"] == 470_000 and f["ipn"] - l["ipn"] == 30_000


def test_v3_59_fx_rate_ip_220_04_three_values():
    a = formy.fx_income_ipn(10_000, 500, 498, 470, 'ip_A')["ipn"]
    form = formy.fx_income_ipn(10_000, 500, 498, 470, 'form_220_04')["ipn"]
    b = formy.fx_income_ipn(10_000, 500, 498, 470, 'ip_B')["ipn"]
    assert (a, form, b) == (500_000, 498_000, 470_000)
