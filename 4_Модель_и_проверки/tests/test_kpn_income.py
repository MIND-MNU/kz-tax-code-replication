import pytest
from nk.kpn.income import SGD_KINDS, fx_difference_income, total_annual_income, total_annual_income_with_adjustment


def test_kinds_count():
    assert len(SGD_KINDS) == 31 and SGD_KINDS[12] == 'дивиденды'


def test_sum_without_vat():
    assert total_annual_income({1: 1000, 12: 200, 31: 50}, vat_excise_included=120) == 1130
    with pytest.raises(KeyError):
        total_annual_income({32: 1})


def test_fx_difference():
    assert fx_difference_income(100, 40) == 60 and fx_difference_income(10, 40) == 0


def test_adjustment_can_go_negative():
    assert total_annual_income_with_adjustment({1: 100}, adjustment_256=-300) == -200
