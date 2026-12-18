from nk.analysis import formy as F


def test_v3_57_mfca_220_08_form_exempts_ip_income_that_law_taxes():
    assert F.ip_mfca_220_08_ipn(10_000_000, literal=False) == 1_000_000
    assert F.ip_mfca_220_08_ipn(10_000_000, literal=True) == 0
