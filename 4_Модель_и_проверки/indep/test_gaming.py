import pytest
from indep.gaming import *
from indep.constants import MRP


def test_rates():
    assert monthly_rate("table") == 1660 * MRP
    assert monthly_rate("machine") == 60 * MRP
    assert monthly_rate("e_totalizator") == 4000 * MRP
    assert monthly_rate("e_bookmaker", 5000) == 3000 * 5000


def test_payer():
    assert is_payer(True, "casino") and not is_payer(False, "casino")
    assert not is_payer(True, "lottery")


def test_month_factor():
    assert month_factor(commissioned_day=15) == 1
    assert month_factor(commissioned_day=16) == 0.5
    assert month_factor(retired_day=15) == 0.5
    assert month_factor(retired_day=16) == 1
    assert month_factor() == 1


def test_quarter_and_year():
    assert quarter_tax([("machine", [1, 1, 1])]) == 3 * 60 * MRP
    assert quarter_tax([("table", [0.5, 1, 1])]) == 2.5 * 1660 * MRP
    assert year_tax([("machine", 10)]) == 10 * 60 * MRP * 12
