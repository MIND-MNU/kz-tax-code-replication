def test_cfc_ipn_other_income_v3_32():
    from nk.ipn.reductions import cfc_ipn
    assert cfc_ipn(10_000_000) == 1_000_000
    assert round(cfc_ipn(10_000_000, other_annual_income=30_000_000)) == 1_161_875
    assert cfc_ipn(10_000_000, 'B', other_annual_income=30_000_000) == cfc_ipn(10_000_000, 'B')

