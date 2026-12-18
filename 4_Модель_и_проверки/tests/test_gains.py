from datetime import date
import pytest
from nk.ipn.gains import (ddu_assignment_exempt, gain_on_contribution, gain_on_sale, gift_cost, housing_exempt_ddu,
                          real_estate_cost, share_cost, vehicle_gain_taxable, vehicle_import_cost)


def test_sale_gain_and_loss():
    assert gain_on_sale(10, 4) == 6
    assert gain_on_sale(4, 10) == 0


def test_contribution_capped_by_payment():
    assert gain_on_contribution(100, 80, 30) == 50
    assert gain_on_contribution(100, 150, 30) == 70
    assert gain_on_contribution(10, 80, 30) == 0


def test_gift_chain_real_estate():
    assert gift_cost('real_estate', previously_taxed=5, market_inherited=9, assessed=3) == 5
    assert gift_cost('real_estate', market_inherited=9, assessed=3) == 9
    assert gift_cost('real_estate', assessed=3) == 3
    assert gift_cost('real_estate') == 0


def test_gift_chain_land_uses_cadastre():
    assert gift_cost('land', cadastre=7, assessed=3) == 7


def test_gift_chain_vehicle_and_gold_no_assessed():
    assert gift_cost('vehicle', assessed=3, cadastre=4) == 0
    assert gift_cost('gold', market_inherited=8) == 8


def test_real_estate_cost_rules():
    assert real_estate_cost(documented=100) == 100
    assert real_estate_cost(documented=None, fallback=60) == 60
    assert real_estate_cost() == 0
    assert real_estate_cost(documented=100, preferential_jurisdiction=True) == 0
    assert real_estate_cost(documented=100, area_share=0.25) == 25


def test_vehicle_import_cost():
    assert vehicle_import_cost(100, 12, 30, from_eaeu=True) == 112
    assert vehicle_import_cost(100, 12, 30, from_eaeu=False) == 142


@pytest.mark.parametrize('kind,reg,exp', [
    ('kz', date(2025, 1, 10), 0.0), ('kz', date(2025, 6, 1), 50.0), ('foreign', date(2020, 1, 1), 50.0),
    ('vessel', date(2000, 1, 1), 50.0)])
def test_vehicle_gain_terms(kind, reg, exp):
    assert vehicle_gain_taxable(150, 100, kind, reg, date(2026, 1, 10)) == exp


def test_share_cost_proportional():
    assert share_cost([100, 50], 0.4) == 60
    assert share_cost([], 0.4) == 0


def test_ddu_three_years():
    assert ddu_assignment_exempt(date(2023, 3, 1), date(2026, 3, 1))
    assert not ddu_assignment_exempt(date(2023, 3, 2), date(2026, 3, 1))
    assert not ddu_assignment_exempt(date(2020, 1, 1), date(2026, 3, 1), reg_acquired_via_assignment=date(2024, 1, 1))


def test_housing_ddu_two_or_three_years():
    assert housing_exempt_ddu(date(2024, 1, 1), None, date(2026, 1, 1))
    assert housing_exempt_ddu(date(2025, 6, 1), date(2022, 12, 1), date(2025, 12, 1))
    assert not housing_exempt_ddu(date(2025, 6, 1), date(2023, 6, 1), date(2025, 12, 1))


from nk.ipn.gains import fifo_cost, securities_gain, sme_asset_gain


def test_securities_netting_within_year():
    assert securities_gain([10, -8]) == (2, 0)
    assert securities_gain([-5, 2]) == (0, 0)


def test_securities_privileged_separate():
    assert securities_gain([10], [-3, 1]) == (10, 0)


def test_digital_vs_securities_asymmetry():
    # те же две операции: бумаги дают базу 2, цифровые активы (по каждой операции) 10
    assert securities_gain([10, -8])[0] == 2
    assert gain_on_sale(18, 8) + gain_on_sale(2, 10) == 10


def test_fifo_cost():
    lots = [(10, 100.0), (10, 300.0)]
    assert fifo_cost(lots, 5) == 50
    assert fifo_cost(lots, 15) == 100 + 150


def test_sme_asset_per_asset():
    assert sme_asset_gain(150, 100) + sme_asset_gain(50, 100) == 50


def test_gift_chain_derivative_and_digital():
    for k in ('derivative', 'digital', 'security'):
        assert gift_cost(k, previously_taxed=3, market_inherited=9) == 3
        assert gift_cost(k, market_inherited=9, assessed=4) == 9
        assert gift_cost(k) == 0


def test_cost_zero_when_no_rule_applies():
    """НК ст. 384 п. 10, ст. 385 п. 7-8, ст. 387 п. 7-8: стоимость 0, весь доход от цены."""
    from nk.ipn.gains import fifo_cost
    assert gain_on_sale(500, 0) == 500
    assert fifo_cost([(10, 0.0)], 4) == 0
    assert gain_on_sale(500, fifo_cost([(10, 0.0)], 10)) == 500


def test_derivative_settled_by_underlying():
    """НК ст. 388 п. 1 ч. 2: поставочный ПФИ учитывается по правилам базового актива."""
    from nk.ipn.gains import derivative_gain
    assert derivative_gain(10, 4) == 6
    assert derivative_gain(10, 4, settled_by_underlying=True, underlying_gain=0) == 0     # например, жильё свыше двух лет
    with pytest.raises(ValueError):
        derivative_gain(10, 4, settled_by_underlying=True)


def test_a84_a85_a86():
    assert real_estate_cost(documented=20_000_000, fallback=35_000_000, special_case=2) == 35_000_000
    assert real_estate_cost(documented=20_000_000, fallback=35_000_000, special_case=4) == 20_000_000
    assert real_estate_cost(documented=None, fallback=35_000_000, special_case=4) == 35_000_000
    assert share_cost([(10_000_000, 6_000_000)]) == 6_000_000
    assert share_cost([5, (3, 9)], 0.5) == 4
    from nk.ipn.reductions import reduction_400
    assert reduction_400(14, 3_000_000, moral_damage=1_000_000) == 2_000_000


def test_derivative_cost_zero_preferential_st388_p5():
    """НК ст. 388 п. 5: ПФИ, зарегистрированный в государстве с льготным налогообложением, имеет стоимость 0: прирост равен цене."""
    from nk.ipn.gains import derivative_gain
    assert derivative_gain(1_000_000, 400_000) == 600_000
    assert derivative_gain(1_000_000, 400_000, registered_in_preferential=True) == 1_000_000
    # поставочный ПФИ из исключения скобок п. 5: стоимость не обнуляется, доход по базовому активу
    assert derivative_gain(0, 400_000, settled_by_underlying=True, underlying_gain=50_000, registered_in_preferential=True) == 50_000


def test_digital_cost_zero_preferential_st389_p5():
    """НК ст. 389 п. 5: цифровые активы из источников в льготном государстве имеют стоимость 0; условие другое, чем в ст. 388 п. 5."""
    from nk.ipn.gains import digital_asset_gain
    assert digital_asset_gain(2_000_000, 500_000) == 1_500_000
    assert digital_asset_gain(2_000_000, 500_000, from_preferential_source=True) == 2_000_000
    assert digital_asset_gain(300_000, 500_000) == 0
