from datetime import date
import pytest
from nk.ipn.ip_income import (claim_assignment_gain, ddu_claim_gain, ip_assessable_income, ip_taxable_income,
                              practice_income_date, practice_tax_by_month)


def test_ip_taxable_and_assessable():
    t = ip_taxable_income(1000, 50, 600, -20)       # 1000+50-600-20
    assert t == 430
    assert ip_assessable_income(t, 30, 100) == 300
    assert ip_assessable_income(t, 30, 500) == 0


def test_practice_dates():
    assert practice_income_date(date(2026, 3, 1), date(2026, 3, 5)) == date(2026, 3, 1)
    assert practice_income_date(None, date(2026, 3, 5)) == date(2026, 3, 5)
    assert practice_income_date(date(2026, 3, 1), None, date(2026, 4, 2)) == date(2026, 4, 2)


def test_practice_tax_months_no_netting():
    assert practice_tax_by_month([100, -50, 200]) == pytest.approx(27.0)


def test_claim_gain():
    assert claim_assignment_gain(120, 100) == 20
    assert claim_assignment_gain(80, 100) == 0
    assert claim_assignment_gain(150, 100, acquired_cost=30) == 30


def test_ddu_gain():
    assert ddu_claim_gain(120, 100, 2.9) == 20
    assert ddu_claim_gain(120, 100, 3.0) == 0
    assert ddu_claim_gain(120, 100, 5, acquired_cost=110, years_since_acquired=1) == 10
    assert ddu_claim_gain(120, 100, 5, acquired_cost=110, years_since_acquired=3) == 0
