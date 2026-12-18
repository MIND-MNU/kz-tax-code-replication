"""Тесты НК ст. 688-691: постоянное учреждение нерезидента."""
from datetime import date
import pytest
from nk.nonres import pe_tax as p


def test_688_gross_income():
    assert p.pe_gross_income(100, 10, 20, 30) == 160
    assert p.pe_gross_income(100, related_to_pe_activity=False) == 0
    assert p.pe_gross_income(100, received_after_start=False) == 0
    assert p.pe_gross_income(100, 0, 0, 0, fx_gain_excess_over_loss_internal=15) == 85
    assert p.pe_gross_income(10, fx_gain_excess_over_loss_internal=15) == 0


def test_688_arm_length():
    assert p.pe_arm_length_income(80, 100, True) == 100 and p.pe_arm_length_income(80, 100, False) == 80


@pytest.mark.parametrize('kind,exp', [('royalty', 0), ('services', 0), ('loan_interest', 0), ('other', 100), ('mgmt_admin', 0)])
def test_688_deductible(kind, exp):
    assert p.pe_deductible_expense(100, kind) == exp


def test_688_deductible_conditions():
    assert p.pe_deductible_expense(100, 'mgmt_admin', mgmt_admin_related_to_pe_activity=True) == 100
    assert p.pe_deductible_expense(100, 'other', directly_related=False) == 0
    assert p.pe_deductible_expense(100, 'other', documented=False) == 0
    assert p.pe_deductible_expense(100, 'other', deductible_under_code=False) == 0
    assert p.pe_fx_loss_not_deductible(50, 20) == 30 and p.pe_fx_loss_not_deductible(10, 20) == 0


def test_689_net_income():
    assert p.pe_net_income(100_000_000) == pytest.approx(80_000_000)
    assert p.pe_tax_on_net_income(100_000_000) == pytest.approx(12_000_000)
    assert p.pe_tax_on_net_income(100_000_000, 'agri') == pytest.approx(97_000_000 * 0.15)
    assert p.pe_tax_on_net_income(-5) == 0
    assert p.pe_total_burden(100_000_000) == pytest.approx(32_000_000)
    assert p.pe_net_income_tax_deadline(date(2027, 3, 31), reading_64='A') == date(2027, 4, 10)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert p.pe_net_income_tax_deadline(date(2027, 3, 31)) == date(2027, 4, 12)   # 10.04.2027 суббота


def test_690():
    assert p.agent_pe_withholding_applies('work_service_kz', False, False)
    assert not p.agent_pe_withholding_applies('work_service_kz', True, False)
    assert not p.agent_pe_withholding_applies('joint_project', False, True)
    assert not p.agent_pe_withholding_applies('other', False, False)
    assert p.agent_pe_withholding(100_000_000) == 20_000_000
    r = p.pe_credit_for_withheld(12_000_000, 20_000_000, True)
    assert r == {'to_pay': 0.0, 'carry_forward': 8_000_000}
    assert p.pe_credit_for_withheld(12_000_000, 5_000_000, True) == {'to_pay': 7_000_000, 'carry_forward': 0.0}
    assert p.pe_credit_for_withheld(12_000_000, 20_000_000, False)['to_pay'] == 12_000_000
    assert p.pe_credit_for_withheld(12_000_000, 5_000_000, True, carry_forward_in=7_000_000)['to_pay'] == 0
    assert p.treaty_refund_not_related(100, False) == 100 and p.treaty_refund_not_related(100, True) == 0 and p.treaty_refund_not_related(100, False, False) == 0


def test_691():
    assert p.unregistered_pe_withholding(50_000_000) == 10_000_000
    assert p.late_registration_tax(12_000_000, 5_000_000, True) == 7_000_000
    assert p.late_registration_tax(12_000_000, 5_000_000, False) == 12_000_000
    assert p.late_registration_tax(12_000_000, 20_000_000, True) == 0


def test_690_carry_forward_limitation_a2_53():
    from nk.admin.obligation import limitation_years
    y3, y5 = limitation_years(), limitation_years(large_entrepreneur=True)
    cf = {2022: 4_000_000, 2024: 1_000_000}
    r = p.pe_credit_for_withheld(10_000_000, 0, True, carry_forwards_by_year=cf, current_year=2026, limitation_years=y3)
    assert r['to_pay'] == 9_000_000          # перенос 2022 (4 года) не зачитывается
    r = p.pe_credit_for_withheld(10_000_000, 0, True, carry_forwards_by_year=cf, current_year=2026, limitation_years=y5)
    assert r['to_pay'] == 5_000_000
