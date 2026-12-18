import pytest
from nk.kpn import deduct_general as D

MRP = 4325


def test_general():
    assert D.general_deduction(100, True, True) == 100
    assert D.general_deduction(100, False, True) == 0 and D.general_deduction(100, True, False) == 0
    assert D.general_deduction(100, True, True, capital=True) == 0
    assert D.deduction_once({'a': 5, 'b': 7}) == 12


def test_258():
    assert D.natural_loss_deduction(50, 30) == 30 and D.natural_loss_deduction(10, 30) == 10
    assert D.membership_fees_deduction(100 * MRP, 20, MRP) == 20 * MRP
    assert D.membership_fees_deduction(500, 20, MRP, nap_limit=300) == 300
    assert D.social_payments_deduction(100, 80) == 80 and D.social_payments_deduction(50, 80) == 50
    assert D.ad_goods_deduction(1000, 10, 5 * MRP) == 10000
    assert D.ad_goods_deduction(1000, 10, 5 * MRP + 1) == 0


def test_travel():
    assert D.per_diem_deduction(500000) == 500000 and D.per_diem_deduction(5, False) == 0
    assert D.travel_deduction(100, 200, 50, 10, intra_city_fare=20) == 340
    assert D.travel_deduction(100, 200, 50, documented=False) == 0
    assert D.board_member_trip_deduction(10, 20, 30, 5) == 65


def test_representation_and_vat():
    assert D.representation_deduction(500, 100000) == 500
    assert D.representation_deduction(5000, 100000) == 1000
    assert D.representation_deduction(500, 100000, documented=False) == 0
    assert D.vat_to_deduction(160) == 160 and D.vat_to_deduction(160, True) == 0


def test_a65_deductions():
    assert D.inventory_method_change_deduction(-2_000_000) == 2_000_000 and D.inventory_method_change_deduction(5) == 0
    assert D.fx_indexation_expense(100, False) == 0 and D.fx_indexation_expense(100) == 100
    assert D.penalty_deduction(100, related_party_loan=True) == 0 and D.penalty_deduction(100) == 100
    assert D.vat_in_cost_kind('unrealized_turnover') == 'cost' and D.vat_in_cost_kind('other') == 'deduction'
    assert D.vat_in_cost_kind('adjustment') == 'deduction' and D.vat_in_cost_kind('adjustment', depreciable=False) == 'initial_cost'
    assert D.vat_in_cost_kind('adjustment', used_for_income=False) == 'cost'
    assert D.vat_in_cost_kind('adjustment', used_for_income=False, depreciable=False) == 'initial_cost'   # ст. 259 п. 5
    assert D.travel_deduction(0, 0, 0, disability_lodging=50) == 50
    assert D.travel_deduction(0, 0, 0, disability_lodging=50, inpatient=True) == 0
    assert D.board_member_trip_deduction(10, 0, 0, body_is_supreme=True) == 0


def test_a65b():
    assert D.vat_to_deduction(1_600_000, kind='unrealized_turnover') == 0
    assert D.vat_to_deduction(1_600_000, kind='other') == 1_600_000
    assert D.vat_to_deduction(100) == 100
    assert D.moral_damage_deduction(100, moral=True) == 0 and D.moral_damage_deduction(100) == 100


def test_membership_fees_earlier_periods_r25():
    D2 = D
    assert D2.membership_fees_deduction(86_500, 20, MRP, earlier=((86_500, 20, MRP),)) == 86_500
    assert D2.membership_fees_deduction(86_500, 20, MRP, earlier=((86_500, 20, MRP),), reading='B') == 173_000
    assert D2.membership_fees_deduction(100, 20, MRP, nap_limit=300, paid_npp=500) == 100 + 300


def test_npp_limit_order_137():
    m0 = 3932
    assert D.npp_limit(60000 * m0, m0, MRP) == 0.0
    assert D.npp_limit(60000 * m0 + 1, m0, MRP) == 160 * MRP == 692000
    assert D.npp_limit(1500000 * m0, m0, MRP) == 160 * MRP
    assert D.npp_limit(1500000 * m0 + 1, m0, MRP) == 4400 * MRP == 19030000
    assert D.membership_fees_deduction(1000000, 20, MRP, nap_limit=D.npp_limit(100000 * m0, m0, MRP)) == 692000
