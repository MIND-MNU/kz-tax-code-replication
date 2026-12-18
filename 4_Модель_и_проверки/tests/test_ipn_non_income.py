

def test_a81():
    from nk.ipn.non_income import field_allowance_taxable, debt_forgiveness_not_income, gift_or_inheritance_not_income
    assert field_allowance_taxable(30_000, 20) == 81_000 and field_allowance_taxable(20_000, 20) == 0
    assert not debt_forgiveness_not_income(related_to_bank=True, collateral_sold_below_principal=True)
    assert debt_forgiveness_not_income(collateral_sold_below_principal=True)
    assert not gift_or_inheritance_not_income(received_by_ip_for_business=True)
