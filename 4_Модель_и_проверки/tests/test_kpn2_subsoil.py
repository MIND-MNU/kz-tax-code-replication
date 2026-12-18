"""Тесты НК ст. 297-302, 314, 315, 317, 318."""
import pytest
from nk.kpn2 import subsoil as s


def test_297_298_299():
    assert s.balance_adjustment_income(500, 300, 100) == {'income': 100, 'balance_end': 0.0}
    assert s.balance_adjustment_income(300, 300, 100) == {'income': 0.0, 'balance_end': 100}
    assert s.liquidation_fund_excess_income(1000, 700, 100, True) == 200
    assert s.liquidation_fund_excess_income(1000, 700, 400, True) == 0 and s.liquidation_fund_excess_income(1000, 700, 0, False) == 0
    assert s.liquidation_fund_excess_income(500, 700, 0, True) == 0
    assert s.in_kind_tax_payment(1000, 600) == {'income': 1000, 'deduction_cost': 600, 'deduction_art272': 1000}


def test_300():
    assert s.vat_deduction_psa_consortium(1000, 0.25, True) == 250
    assert s.vat_deduction_psa_consortium(1000, 0.25, False) == 0 and s.vat_deduction_psa_consortium(1000, 0.25, True, goods_under_art314=True) == 0
    assert s.vat_deduction_psa_consortium(1000, 1.5, True) == 1000


def test_301():
    assert s.liquidation_fund_deduction(500) == 500 and s.liquidation_fund_deduction(500, in_resident_second_tier_bank=False) == 0 and s.liquidation_fund_deduction(500, contract_on_subsoil=False) == 0
    assert s.misuse_income(100, 2024, 2026) == {'income_period': 2024, 'income': 100}
    assert s.misuse_income(100, 2018, 2026) == {'income_period': 2022, 'income': 100}
    assert s.misuse_income(100, 2018, 2026, reading_73='B') == {'income_period': 2014, 'income': 100}
    assert s.misuse_income(100, 2024, 2026, reading_73='B') == {'income_period': 2024, 'income': 100}
    assert s.transferred_fund_received(1000, True) == {'income': 0.0, 'deduction': 0.0}
    assert s.transferred_fund_received(1000, False) == {'income': 1000, 'deduction': 0.0}
    assert s.liquidation_expenses_deduction(500, 200) == 300 and s.liquidation_expenses_deduction(100, 200) == 0


def test_302():
    assert s.research_deduction(5_000_000, 1_000_000_000, 2_000_000) == 5_000_000      # лимит 10 000 000 - 2 000 000
    assert s.research_deduction(9_000_000, 1_000_000_000, 2_000_000) == 8_000_000
    assert s.research_deduction(9_000_000, 100_000_000, 2_000_000) == 0
    assert s.research_deduction(1, 1_000_000_000, 0, recipient_ok=False) == 0


def test_314_315():
    assert s.unproductive_well_costs(100, 50, True) == {'to_pre_production_group': 100, 'deduction_now': 50}
    assert s.unproductive_well_costs(100, 50, False)['deduction_now'] == 0
    assert s.non_contract_expense('before_contract') and not s.non_contract_expense('before_contract', signature_bonus=True)
    assert s.non_contract_expense('transferred_art312') and not s.non_contract_expense('other')


def test_317_318():
    assert s.training_social_deduction(300, 200, 250, 500) == {'deduction_now': 450, 'to_pre_production_group': 0.0}
    assert s.training_social_deduction(300, 200, 250, 500, before_production=True) == {'deduction_now': 0.0, 'to_pre_production_group': 450}
    assert s.training_expense_kind_ok('social_infrastructure') and not s.training_expense_kind_ok('travel')
    for k in ('additional_payment_psa', 'sale_costs_of_in_kind_minerals', 'value_at_state_recipient', 'value_of_in_kind_volumes'):
        assert s.non_deductible_subsoil(k)
    assert not s.non_deductible_subsoil('wages')


def test_in_kind_tax_payment_reading():
    a = s.in_kind_tax_payment(1_000_000, 400_000)
    b = s.in_kind_tax_payment(1_000_000, 400_000, reading='B')
    assert a['deduction_cost'] + a['deduction_art272'] == 1_400_000 and b['deduction_cost'] + b['deduction_art272'] == 1_000_000


def test_in_kind_reading_c_a2_49():
    from nk.kpn2 import subsoil as sb
    a = sb.in_kind_tax_payment(1_000_000, 400_000)
    assert a['deduction_cost'] + a['deduction_art272'] == 1_400_000
    b = sb.in_kind_tax_payment(1_000_000, 400_000, reading='B')
    assert b['deduction_cost'] + b['deduction_art272'] == 1_000_000
    c = sb.in_kind_tax_payment(1_000_000, 400_000, reading='C')
    assert c['deduction_cost'] + c['deduction_art272'] == 400_000
