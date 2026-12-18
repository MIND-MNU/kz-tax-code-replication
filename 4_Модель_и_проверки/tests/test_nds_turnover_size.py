import pytest
from nk.nds import turnover_size as S


def test_basic_sizes():
    assert S.sale_size(100) == 100 and S.sale_size(100, installment_payments_total=120) == 120 and S.sale_size(100, payment_for_third_party_commission=3) == 3
    assert S.excise_in_turnover(50, True) == 0 and S.excise_in_turnover(50) == 50
    assert S.remainder_goods_turnover(80, 90) == 90 and S.remainder_goods_turnover(80, 70) == 80
    assert S.fx_to_tenge(10, 500) == 5000
    assert S.pledge_size('sale', price_excl_vat=7) == 7 and S.pledge_size('to_pledgee', assessed_value=9) == 9


def test_special_cases():
    assert S.enterprise_sale_size(100, 300, 400, 200) == 200
    assert S.finance_lease_size('early_repaid', total_payments=100, taxed_part=60) == 40 and S.finance_lease_size('fee', accrued_fee=5) == 5
    assert S.free_use_asset_size(1200, 120, 3, 16) == pytest.approx(1200 / 120 * 3 / 0.16)
    assert S.claim_assignment_size(90, 100) == 0 and S.claim_assignment_size(120, 100) == 20
    assert S.claim_assignment_size(0, 0, loan_interest_in_price=10, interest_receivable=4) == 6
    assert S.commission_size(10, 5) == 15
    assert S.settlement_to_employee_size(116, 16) == pytest.approx(100)
    assert S.special_margin_size('outbound_tour', 100, 70, 10) == 20 and S.special_margin_size('car_from_individuals', 50, 60) == 0
    assert S.distribution_to_participant_size(100, 40) == 60 and S.distribution_to_participant_size(30, 40) == 0
    assert S.nonresident_purchase_size(1000, 200) == 1200
    with pytest.raises(ValueError):
        S.special_margin_size('x', 1)


def test_adjustments():
    assert S.adjust_turnover(100, -30, 'discount') == -30 and S.adjust_turnover(100, -150, 'return') == -100
    assert S.adjust_turnover(100, 20, 'price_change') == 20 and S.adjust_turnover(100, 20, 'price_change', has_documents=False) == 0
    assert S.adjust_turnover(100, -20, 'return', is_error_fix=True) == 0
    assert S.doubtful_claim_reduction(80, 100, years_since_period_start=3) == 80 and S.doubtful_claim_reduction(150, 100, debtor_excluded_bankrupt=True) == 100
    assert S.doubtful_claim_reduction(80, 100, years_since_period_start=2) == 0 and S.doubtful_claim_reduction(80, 100, 3, art_267_ok=False) == 0
    assert S.import_size(1000, 300, 160) == 1300 and S.import_size(1000, processing_products=True, processing_cost=200) == 200


def test_islamic_and_free_zone():
    assert S.islamic_bank_size(12) == 12 and S.islamic_bank_size(12, True) == 0 and S.free_zone_loss_size(77) == 77


def test_doubtful_claim_vat_rate_on_turnover_date():
    red = S.doubtful_claim_reduction(1_000_000, 1_000_000, years_since_period_start=3)
    assert S.doubtful_claim_vat_reduction(red, 0.12) == pytest.approx(120_000)
