"""Тесты НК ст. 319, 321, 322, 324."""
import pytest
from nk.kpn2 import finance as f


def test_319():
    assert f.insurer_status('insurer') and f.insurer_status('reinsurer') and f.insurer_status('export_credit_agency') and not f.insurer_status('bank')
    for k in f.INCOME_KINDS + f.REVENUE_KINDS:
        assert f.insurance_income_recognised(k, 'insurer')
    assert not f.insurance_income_recognised('insurance_revenue', 'bank')
    assert not f.insurance_income_recognised('insurance_revenue', 'insurer', fully_recognised_before_2012=True)
    assert not f.insurance_income_recognised('other_insurance_income', 'insurer', other_income_is_art245=True)
    assert f.insurance_income_recognised('other_insurance_income', 'insurer')
    assert not f.insurance_income_recognised('unknown', 'insurer')


def test_319_regress():
    assert f.regress_income(100) == 100
    assert f.regress_income(100, True, 300, 1000) == pytest.approx(30)
    assert f.regress_income(100, True, 300, 0) == 0
    assert f.regress_income(-5) == 0


def test_321():
    assert f.claim_assignment_income(150, 100) == 50 and f.claim_assignment_income(80, 100) == 0
    assert f.claim_assignment_income(150, 100, recognized_before=20) == 30
    assert f.claim_assignment_income(150, 100, art243_option=True, art243_amount=40) == 40
    assert f.claim_assignment_income(150, 100, art243_option=True) == 50


def test_322_324():
    for k in f.DEDUCTION_KINDS:
        assert f.insurance_deduction_allowed(k, 'insurer')
    assert not f.insurance_deduction_allowed('acquisition_costs', 'bank') and not f.insurance_deduction_allowed('wages', 'insurer')
    assert f.premium_deduction(100) == 100 and f.premium_deduction(100, accumulation_insurance=True) == 0
    for p in ('bank_deposits', 'insurer', 'grain_receipts', 'private_entrepreneurs'):
        assert f.guarantee_system_contribution_deduction(p, 70) == 70
    assert f.guarantee_system_contribution_deduction('other', 70) == 0
