from nk.analysis import formy


def test_v3_58_foreign_tax_credit_220_04_cap_is_ipn_not_kpn_rate():
    law = formy.foreign_tax_credit_220_04(10_000_000, 2_000_000, literal=False)
    form = formy.foreign_tax_credit_220_04(10_000_000, 2_000_000, literal=True)
    assert law["ipn_on_foreign"] == 1_000_000 and law["credit"] == 1_000_000 and law["ipn_due_on_foreign"] == 0
    assert form["credit"] == 2_000_000 and form["ipn_due_on_foreign"] == -1_000_000      # зачёт больше исчисленного ИПН
    assert form["credit"] - law["credit"] == 1_000_000
    # уплачено меньше предела: форма и закон совпадают
    assert formy.foreign_tax_credit_220_04(10_000_000, 600_000, literal=True)["credit"] == 600_000
    assert formy.foreign_tax_credit_220_04(10_000_000, 600_000, literal=False)["credit"] == 600_000
