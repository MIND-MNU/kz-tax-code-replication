import pytest
from nk.kpn import fixed_assets as F
from nk.kpn.deductions import depreciation_group


def test_costs():
    assert F.initial_cost(100, 0, 0, 20, 5, 10, 0) == 115
    assert F.initial_cost_free(100, 7) == 107
    assert F.initial_cost_contribution(500, 300, 20) == 320
    assert F.initial_cost_trust_return(1000, 0.25, 2) == 500


def test_balance_and_depreciation_match_existing():
    assert F.balance_end(1000, 200, 100, 50) == 1150
    b = F.balance_end(1000, 200, 100)
    assert F.depreciation('II', b) == pytest.approx(depreciation_group('II', 1000, 200, 100).depreciation)       # согласовано с nk/kpn/deductions.py
    assert F.depreciation('II', 1000) == 250 and F.depreciation('I', 1000, norm=0.5) == 100        # норма не выше предельной
    assert F.depreciation('III', -5) == 0


def test_transition_and_small_balance():
    assert F.transition_depreciation(1_000_000, 'II', 10) == pytest.approx(1_000_000 * 0.0208 * 10)
    assert F.small_balance_deduction(300 * 4325 - 1) == 300 * 4325 - 1
    assert F.small_balance_deduction(300 * 4325) == 0


def test_disposal():
    assert F.disposal_value('sale', price=100, book=70) == 100
    assert F.disposal_value('sale', price=100, book=70, price_is_basis=False) == 70
    assert F.disposal_value('gratuitous', act_value=50, book=80) == 80
    assert F.disposal_value('loss_insured', insurance=30) == 30 and F.disposal_value('loss_uninsured', residual=20) == 20
    assert F.disposal_result_group1(100, 60, 10) == 30
    assert F.deduct_remaining_on_disposal(500) == 0
    with pytest.raises(ValueError):
        F.disposal_value('x')


def test_subsequent_choice():
    assert F.subsequent_costs_choice(100, 'deduct') == (100, 0) and F.subsequent_costs_choice(100, 'balance') == (0, 100)
    with pytest.raises(ValueError):
        F.subsequent_costs_choice(1, 'x')


def test_is_fixed_asset():
    assert F.is_fixed_asset()
    assert not F.is_fixed_asset(False, 1.5, True)
    assert F.is_fixed_asset(False, 1.5, True, concession=True)
    assert not F.is_fixed_asset(used_for_income=False)
    assert not F.is_fixed_asset(no_accounting_depreciation=True)
    assert F.is_fixed_asset(no_accounting_depreciation=True, fair_value_exception=True)
    assert F.is_fixed_asset(lessee_leased_asset=True, concession_object=True)
    for flag in ('fully_deducted_before', 'preference_object_in_control_period', 'indefinite_life_intangible', 'public_use_structure',
                 'subsoil_pre_production', 'lessee_leased_asset'):
        assert not F.is_fixed_asset(**{flag: True})


def test_a68_a69():
    assert F.residual_value_group1(100, 20) == 120
    assert F.reverse_transfer_cost(500, 400) == 400
    assert F.transition_initial_cost(10_000_000, 'II', 60) == 0
    assert round(F.transition_initial_cost(10_000_000, 'II', 60, 'B')) == -2_480_000
    assert F.special_regime_return_cost(1000, 300) == 700


def test_a70_disposal_kinds():
    assert F.lease_return_difference(1000, 400) == 600 and F.lease_return_difference(1000, 1200) == 0
    assert F.declining_cost(1_000_000, 0.25, 2) == 562_500
    assert F.disposal_value('lease_return_lessee', initial_cost=1000, lease_payments_value=300) == 700
    assert F.disposal_value('trust_return', group='II', initial_cost=1_000_000, periods=2) == 562_500
    assert F.disposal_value('trust_return', group='I', residual=77) == 77
    assert F.disposal_value('concession_return', group='II', initial_cost=1_000_000, periods=1, registry_norm=0.5) == 750_000
    assert F.disposal_value('concession_return', group='II', initial_cost=1_000_000, periods=1, registry_norm=0.1) == 900_000
    assert F.disposal_value('concession_return', group='III', all_group_assets=True, group_balance=5) == 5


def test_a71():
    assert F.deduct_remaining_on_disposal(3_000_000, group='II', all_group_assets=True) == 3_000_000
    assert F.deduct_remaining_on_disposal(3_000_000, group='II', all_group_assets=True, gratuitous=True) == 0
    assert F.deduct_remaining_on_disposal(3_000_000, group='II') == 0
    assert F.depreciation('II', 1000, months=6) == 125


def test_a68v_annulment_recalc():
    assert F.preference_annulment_recalc(1_000_000, 'II', 2026, 2027) == {2026: 250_000, 2027: 187_500}


def test_trust_return_razvilka_r23_and_groundwater():
    from nk.kpn.fixed_assets import initial_cost_trust_return as f
    from nk.kpn.deduct_other import preference_object_eligible as e
    assert f(1_000_000, 0.25, 5) == 0 and f(1_000_000, 0.25, 5, reading='B') == pytest.approx(-250_000)
    assert not e('machine', subsoil_contract=True) and e('machine', subsoil_contract=True, subsoil_only_groundwater=True)
