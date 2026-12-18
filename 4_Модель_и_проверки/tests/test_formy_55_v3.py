from nk.analysis import formy as F


def test_v3_55_vat_additional_credit_negative_not_floored_in_form():
    # начислено 3 000 000, зачёт 2 000 000, превышение на начало 4 000 000
    assert F.vat_additional_credit_law(3e6, 2e6, 4e6) == 0
    assert F.vat_additional_credit_form_literal(3e6, 0, 2e6, 4e6) == -2_400_000      # (3 - 2 - 4) x 80%
    assert F.vat_credit_025_law(3e6, 2e6, 4e6) == 2_000_000
    assert F.vat_credit_025_form_literal(3e6, 0, 2e6, 4e6) == -400_000
    # импорт на результат не влияет
    assert F.vat_additional_credit_form_literal(3e6, 1e6, 2e6, 4e6) == -2_400_000
    # неотрицательная разница: совпадают
    assert F.vat_additional_credit_form_literal(10e6, 1e6, 3e6, 0) == F.vat_additional_credit_law(10e6, 3e6, 0) == 5_600_000
