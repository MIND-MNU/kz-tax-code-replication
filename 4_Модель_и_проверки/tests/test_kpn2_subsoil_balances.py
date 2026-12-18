"""Тесты НК ст. 303-313."""
from datetime import date
import pytest
from nk.kpn2 import subsoil_balances as b


def test_303_304():
    for k in b.IN_SCOPE_CONTRACTS:
        assert b.paragraph_applies(k)
    for k in b.OUT_OF_SCOPE_CONTRACTS:
        assert not b.paragraph_applies(k)
    assert b.paragraph_applies('common_minerals_nonmetal_groundwater_mud', part_of_hydrocarbon_or_solid_contract=True)
    assert not b.paragraph_applies('other')
    d1, d2 = date(2026, 3, 1), date(2026, 5, 1)
    assert b.production_start_date('hydrocarbons', d2, d1) == d1 and b.production_start_date('hydrocarbons') is None
    assert b.production_start_date('solid', mining_after_preparatory_works=d2, notification_date=d1) == d1
    assert b.production_start_date('solid', mining_after_preparatory_works=d2, notification_date=d1, solid_choice='mining') == d2
    assert b.production_start_date('solid', mining_after_preparatory_works=d2, notification_date=d1, solid_choice='notification') == d1
    with pytest.raises(ValueError):
        b.production_start_date('x')


def test_305():
    assert b.group_inclusion(100, 100) == 100 and b.group_inclusion(150, 100) == 100
    assert b.group_inclusion(100, 100, 'complex_onshore') == 150 and b.group_inclusion(100, 100, 'complex_offshore') == 200
    assert b.group_inclusion(100, 100, 'gas_onshore') == 100
    assert b.post_production_costs_regime(True) == 'general_rules' and b.post_production_costs_regime(False) == 'pre_production_group'


def test_306():
    assert b.max_amortization_rate(True) == 0.375 and b.max_amortization_rate(False) == 0.25
    assert b.amortization(800_000_000, 0.25) == 200_000_000
    assert b.amortization(800_000_000, 0.5) == 200_000_000                 # выше предела: 25%
    assert b.amortization(800_000_000, 0.5, offshore_complex_within_period=True) == 300_000_000
    assert b.amortization_start_period('own_contract', production_start_year=2027) == 2027
    assert b.amortization_start_period('continuing_or_other', transfer_year=2028) == 2028 and b.amortization_start_period('non_contract', transfer_year=2029) == 2029
    with pytest.raises(ValueError):
        b.amortization_start_period('x')


def test_307():
    assert b.opening_balance(1000, 250) == 750
    assert b.closing_balance(1000, 300, 0, 0, 0, 0, 100, 0, 200) == 1000
    assert b.closing_balance(0, 500, 50, 20, 30, 10, 5, 15, 25) == 565


def test_308_312_313():
    assert b.transfer_to_continuing_contracts(1000, 0.5, [30, 70]) == [150, 350]
    assert b.transfer_to_continuing_contracts(1000, 1.0, [30, 70], [0.6, 0.4]) == [600, 400]
    with pytest.raises(ValueError):     # было [0, 0] (баланс пропадал молча), по норме удельный вес при нулевых запасах не определён (ст. 308 п. 3)
        b.transfer_to_continuing_contracts(1000, 1.0, [0, 0])
    assert b.art309_items()[0] == 'include_in_pre_production_group'
    assert b.transfer_without_continuing_contract(1000, 1.0, [0.25, 0.75]) == [250, 750]
    assert b.transferable_group_distribution(900, None, [1, 2]) == [300, 600]
    assert b.transferable_group_distribution(900, [0.5, 0.5], [1, 2]) == [450, 450]
    assert b.transferable_group_distribution(900, None, [0, 0]) == [0, 0]
    assert b.transferable_group_return(400, True, False) == 400 and b.transferable_group_return(400, False, True) == 400 and b.transferable_group_return(400, False, False) == 0
    assert b.transferable_group_forms_deduction_by_art306() == 'art306_separate_accounting'


def test_310_311():
    assert b.corrections_art310(100, 50, 30, 20, 25) == 100 + 50 + 30 + 25
    assert b.corrections_art310(0, 0, 30, 20, 10, project='complex_offshore', previously_applied_coefficient=2.0) == 60 + 40
    assert b.corrections_art310(0, 0, 30, 0, 0, project='gas_onshore', previously_applied_coefficient=1.5) == 30
    assert b.contract_end_deduction(500) == {'deduction': 500, 'balance_end': 0.0}
    assert b.contract_end_deduction(500, True) == {'deduction': 0.0, 'balance_end': 500}


def test_307_310_b2_7():
    import pytest
    from nk.kpn2 import subsoil_balances as b
    # ст. 308 п. 2 пп. 1): перенос уменьшает баланс источника
    assert b.closing_balance(1_000_000, transferred_out_art308=1_000_000) == 0
    with pytest.raises(ValueError):
        b.transfer_to_continuing_contracts(1000, 1.0, [1, 1], year=2026, continuing_contract_year=2027)
    assert b.transfer_to_continuing_contracts(1000, 1.0, [1, 1], year=2027, continuing_contract_year=2027) == [500, 500]
    # ст. 309: условия включения
    assert b.art309_inclusion(500, True, True) == 500 and b.art309_inclusion(500, True, False) == 0 and b.art309_inclusion(500, False, True) == 0
    # ст. 310 п. 1: оговорка о невыплаченном вознаграждении
    assert b.balance_after_corrections(1_000_000, 900_000, 300_000) == 300_000
    assert b.balance_after_corrections(1_000_000, 900_000, 300_000, reading='B') == 100_000


def test_closing_balance_financing_interest_reading():
    """НК ст. 310 п. 1 (Р2-3-24): баланс 1 000 000, вознаграждение 300 000, корректировки 900 000."""
    assert b.closing_balance(1_000_000, art310_corrections=900_000, financing_interest_unpaid=300_000) == 300_000
    assert b.closing_balance(1_000_000, art310_corrections=900_000, financing_interest_unpaid=300_000, reading='B') == 100_000
