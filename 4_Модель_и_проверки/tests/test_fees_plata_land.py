import pytest
from datetime import date
from nk.fees import plata_land as P

M = 4325


def test_payer():
    assert P.is_payer('land_lease') and P.is_payer('subsoil_license')
    assert not P.is_payer('land_lease', kfh_special_regime_use=True) and not P.is_payer('land_lease', concessionaire_within_5y=True)


def test_exploration_rates_and_cliff():
    assert P.exploration_rate_mrp(1, 69) == 15 and P.exploration_rate_mrp(1, 70) == 30 and P.exploration_rate_mrp(1, 120) == 40
    assert P.exploration_rate_mrp(36, 119) == 30 and P.exploration_rate_mrp(37, 59) == 23 and P.exploration_rate_mrp(60, 60) == 50
    assert P.exploration_rate_mrp(61, 49) == 32 and P.exploration_rate_mrp(84, 100) == 80 and P.exploration_rate_mrp(85, 29) == 60
    assert P.exploration_rate_mrp(120, 30) == 80 and P.exploration_rate_mrp(200, 80) == 100
    # Н2-16: один блок сверху удваивает ставку на все блоки
    assert P.exploration_fee(1, 70) - P.exploration_fee(1, 69) == (70 * 30 - 69 * 15) * M
    assert P.exploration_fee(1, 70) / P.exploration_fee(1, 69) == pytest.approx(70 * 30 / (69 * 15))


def test_extraction_and_floor():
    assert P.extraction_fee(2.0) == 900 * M
    assert P.land_lease_floor(100.0, 150.0) == 150.0 and P.land_lease_floor(200.0, 150.0) == 200.0


def test_months_installments():
    assert P.lease_months(None, 4) == 3 and P.lease_months(4, None) == 9
    assert P.lease_plata(1200, 3) == 300
    ins = P.lease_installments(400)
    assert [d for d, _ in ins] == [date(2026, 2, 25), date(2026, 5, 25), date(2026, 8, 25), date(2026, 11, 25)] and all(a == 100 for _, a in ins)
    assert P.lease_installments(300, individual_non_business=True) == [(date(2026, 2, 25), 300)]
    ins2 = P.lease_installments(300, contract_month=6)
    assert [d for d, _ in ins2] == [date(2026, 8, 25), date(2026, 11, 25)] and all(a == 150 for _, a in ins2)
    assert P.early_termination_deadline(4) == date(2026, 5, 25) and P.early_termination_deadline(12) == date(2027, 1, 25)


def test_unused():
    assert P.unused_multiplier(True, False) == 10 and P.unused_multiplier(True, False, row_27_30=True) == 1
    assert P.unused_multiplier(False, True) == 40 and P.unused_multiplier(False, True, distressed_assets_org=True) == 1


def test_subsoil_dates_and_reporting():
    assert P.subsoil_plata_period(5, 1200) == 500
    assert P.subsoil_pay_dates(True, False) == [date(2026, 2, 25)]
    assert P.subsoil_pay_dates(False, True, expiry_quarter=2) == [date(2026, 8, 25)]
    assert P.subsoil_pay_dates(False, True, expiry_quarter=4) == [date(2027, 2, 25)]
    assert P.report_deadline(False) == date(2026, 2, 20) and P.report_deadline(True, 3) == date(2026, 4, 20)
    assert P.report_deadline(True, 12) == date(2027, 1, 20)
    assert P.report_deadline(True, termination_date=date(2026, 6, 1)) == date(2026, 6, 11)


def test_b219_boundary_dates_unused_licence():
    M = 4325
    assert P.exploration_fee(1, 120) == 40 * 120 * M == 20_760_000
    assert P.exploration_fee(1, 120, boundary='younger_group') == 30 * 120 * M == 15_570_000
    assert P.exploration_rate_mrp(1, 121, 'younger_group') == 40 and P.exploration_rate_mrp(1, 70, 'younger_group') == 30
    with pytest.raises(ValueError):
        P.exploration_rate_mrp(1, 5, 'x')
    assert P.lease_installments(300, 6, individual_non_business=True) == [(date(2026, 7, 25), 300)]
    assert P.lease_installments(300, 12, individual_non_business=True) == [(date(2027, 1, 25), 300)]
    assert P.lease_installments(300, 2, individual_non_business=True, contract_day=25) == [(date(2026, 2, 25), 300)]
    assert P.lease_installments(300, 2, individual_non_business=True, contract_day=26) == [(date(2026, 3, 25), 300)]
    assert [d for d, _ in P.lease_installments(400, 2, contract_day=26)] == [date(2026, 5, 25), date(2026, 8, 25), date(2026, 11, 25)]
    assert [d for d, _ in P.lease_installments(400, 2, contract_day=25)][0] == date(2026, 2, 25)
    assert P.lease_installments(400, 12, contract_day=1) == [(date(2027, 2, 25), 400)]
    assert P.unused_multiplier(False, True, distressed_assets_org=True, right_years=7) == 40
    assert P.unused_multiplier(False, True, distressed_assets_org=True, right_years=4) == 1
    assert P.unused_multiplier(True, False, distressed_assets_org=True, right_years=4) == 10
    assert P.unused_multiplier(True, False, distressed_assets_org=True, right_years=3) == 1
    assert P.unused_plata(120_000, 6, 6, 40) == 2_460_000
    assert P.subsoil_pay_dates(False, False) == []
