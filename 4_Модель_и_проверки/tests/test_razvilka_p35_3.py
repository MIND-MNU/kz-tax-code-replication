from nk.analysis import formy


def test_p35_3_dividends_not_applied_deduction_variants():
    a = formy.ipn_270_02_dividends(10_000_000, ded_not_applied=1_000_000, literal=False)
    b = formy.ipn_270_02_dividends(10_000_000, ded_not_applied=1_000_000, literal=False, art409=True)
    assert a["calculated"] == 500_000      # вариант А: НК ст. 411 п. 5
    assert b["calculated"] == 450_000      # вариант Б: НК ст. 409 п. 2
