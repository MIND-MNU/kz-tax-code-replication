from datetime import date
import pytest
from nk.subsoil.bonus import *
import nk.subsoil.historic as H


def test_payer():
    assert is_payer(auction_winner=True) and is_payer(contract_or_license=True)
    assert not is_payer(contract_or_license=True, exclusive_right_after_commercial_discovery=True)
    assert not is_payer()


def test_start():
    assert start_bonus('exploration_hc') == 2800 * 4325 and start_bonus('exploration_solid') == 280 * 4325
    assert start_bonus('exploration_common') == 40 * 4325 and start_bonus('subsoil_space') == 400 * 4325
    assert start_bonus('prod_minerals') == 500 * 4325
    assert start_bonus('prod_minerals', c=1e11, reserves_approved=True) == pytest.approx(1e7)
    assert start_bonus('prod_minerals', c=1e6, reserves_approved=True) == 500 * 4325     # нижний предел
    assert start_bonus('prod_common', c=1e9) == 120 * 4325 and start_bonus('prod_common', c=1e11) == pytest.approx(1e7)
    assert start_bonus('technogenic', c=1e11) == pytest.approx(1e7)
    assert start_bonus('exploration_hc', c=1e12, cp=0, reserves_approved=True) == pytest.approx(4e8)
    with pytest.raises(ValueError):
        start_bonus('x')


def test_hc_production():
    assert start_hc_production(False) == 3000 * 4325
    assert start_hc_production(False, blocks_total=310) == 3000 * 4325 + 10 * 10 * 4325
    assert start_hc_production(True, c=100e9, cp=50e9) == pytest.approx(45e6)
    assert start_hc_production(True, c=1e9) == 10_000 * 4325          # нижний предел
    a = start_hc_production(True, c=100e9, cp=0, blocks_total=100, blocks_approved=50)
    b = start_hc_production(True, c=100e9, cp=0, blocks_total=100, blocks_approved=50, unapproved_pro_rata=True)
    assert a > b and b >= 10_000 * 4325
    assert gas_reserves_value(10, 90, 5, 20) == 1850
    assert start_without_exchange_price('prod_hc') == 10_000 * 4325


def test_final_expansion():
    assert final_bonus(100, 90) == 100 and final_bonus(100, 120) == 120
    assert expansion_bonus(False, 100e6, 15, 100) == pytest.approx(25e6)
    assert expansion_bonus(False, 100e6, 5, 100) == pytest.approx(5e6)
    assert expansion_bonus(True, 100e6, 5, 100, approved_calc=7) == 7
    assert expansion_bonus_cumulative(100e6, 100, 8, 7) == pytest.approx(25e6 - 8e6)


def test_license():
    assert license_bonus('exploration') == 100 * 4325 and license_bonus('production') == 200 * 4325
    assert license_bonus('geological_study') == 50 * 4325 and license_bonus('subsoil_space') == 400 * 4325
    assert license_bonus('artisan', area_m2=10_000) == 9 * 4325
    assert license_bonus('artisan', area_m2=17_000) == 12 * 4325 and license_bonus('artisan', area_m2=17_000, upper_exclusive=False) == 9 * 4325
    assert license_bonus('artisan', area_m2=49_999) == 15 * 4325
    with pytest.raises(ValueError):
        license_bonus('artisan', area_m2=60_000)


def test_dates():
    assert add_workdays(date(2026, 12, 4), 1) == date(2026, 12, 7)
    assert due_date(date(2026, 12, 7), 'license') == date(2026, 12, 22)
    assert due_date(date(2026, 12, 7), 'contract') == date(2027, 1, 7)
    assert tax_period(date(2027, 1, 4)) == (2027, 1)
    assert return_due(2026, 4) == date(2027, 2, 15) and return_due(2026, 2, reading_64='A') == date(2026, 8, 15)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert return_due(2026, 2) == date(2026, 8, 17)   # 15.08.2026 суббота


def test_historic_payer_amounts():
    assert H.is_payer(True, True) and not H.is_payer(True, False)
    assert not H.is_payer(True, True, True, True, True) and H.is_payer(True, True, True, True, False)
    assert not H.is_payer(True, True, exploration_only_contract=True)
    assert H.amounts(100, 30) == {'historic_payment': 70, 'info_fee': 30}
    assert H.obligation_start(date(2020, 1, 1), True, date(2022, 5, 5)) == date(2022, 5, 5)
    assert H.obligation_start(date(2020, 1, 1)) == date(2020, 1, 1)
    assert H.start_of_payment(date(2025, 1, 1), None, date(2026, 6, 1), None, date(2026, 3, 1)) == date(2026, 3, 1)
    assert H.start_of_payment(date(2027, 1, 1), None, None, None, date(2026, 3, 1)) == date(2027, 1, 1)


def test_historic_schedule():
    s = H.schedule(10_000 * 4325, 4325, 2026, 80)
    # было 10.04.2027 (суббота), по норме перенос на 12.04.2027 (НК ст. 769 п. 1 пп. 1), ст. 64 п. 2 ч. 2)
    assert s['kind'] == 'lump' and s['due'] == date(2027, 4, 12)
    s = H.schedule(10_000 * 4325 + 1, 4325, 2026, 80)
    assert s['kind'] == 'quarterly' and s['quarters'] == 5 and s['installment'] == pytest.approx(2500 * 4325)
    big = H.schedule(400_000 * 4325, 4325, 2026, 200)
    assert big['quarters'] == 40 and big['installment'] == pytest.approx(10_000 * 4325)
    short = H.schedule(400_000 * 4325, 4325, 2026, 10)
    assert short['quarters'] == 10
    assert H.schedule(20_000 * 4325, 4325, 2026, 100)['quarters'] == 8
    old = H.schedule(30_000 * 1273, 4325, 2008, 100, pre_2009_mrp=1273)
    assert old['kind'] == 'quarterly'
    assert H.foreign_currency_total(100, 450) == 45000
    assert H.foreign_currency_installment(100, 500, 10) == 5000
    assert H.installment_due(2026, 4) == date(2027, 2, 25) and H.installment_due(2026, 1) == date(2026, 5, 25)
    assert H.return_due('lump', 2026) == date(2027, 3, 31) and H.return_due('q', 2026, 4) == date(2027, 2, 15)


def test_start_of_payment_reading():
    assert H.start_of_payment(None, None, date(2026, 3, 1), None, date(2026, 9, 1)) == date(2026, 9, 1)
    assert H.start_of_payment(None, None, date(2026, 3, 1), None, date(2026, 9, 1), 'B') == date(2026, 3, 1)
    assert H.start_of_payment(None, None, None, None, date(2026, 9, 1), 'B') == date(2026, 9, 1)


def test_bonus_payer_exploration_paid_and_upper_bound():
    from nk.subsoil.bonus import is_payer, license_bonus
    assert not is_payer(contract_or_license=True, exclusive_right_after_commercial_discovery=True)
    assert is_payer(contract_or_license=True, exclusive_right_after_commercial_discovery=True, exploration_bonus_paid=False)
    assert license_bonus('artisan', area_m2=50_000) == 15 * 4325 == 64_875 and license_bonus('artisan', area_m2=50_000, upper_exclusive=False) == 64_875


def test_schedule_small_old_contract():
    # 1273 тг: МРП на 1.1.2009, допущение до получения закона о бюджете 2009 года (NEED_SOURCES.md)
    small = H.schedule(5_000 * 1273, 4325, 2008, 100, pre_2009_mrp=1273)
    assert small['kind'] == 'lump' and small['amount'] == 6_365_000
    assert H.schedule(5_000 * 1273, 4325, 2008, 100, pre_2009_mrp=1273, small_old_reading='B')['kind'] == 'quarterly'
    assert H.schedule(30_000 * 1273, 4325, 2008, 100, pre_2009_mrp=1273)['kind'] == 'quarterly'


def test_complex_initial_cost_and_amortization_cap():
    import pytest
    from nk.subsoil import general as G
    w = G.complex_window(2024, 2024, None, 2030)
    assert G.complex_initial_cost(100, 'complex_offshore', 2026, w) == 200 and G.complex_initial_cost(100, 'complex_onshore', 2026, w) == 150
    assert G.complex_initial_cost(100, 'gas_onshore', 2026, w) == 100 and G.complex_initial_cost(100, 'complex_offshore', 2026, None) == 100
    assert G.complex_amortization(1000, 0.5, 'I', 'complex_offshore', 2026, w) == 150
    assert G.complex_amortization(1000, 0.2, 'IV', 'complex_onshore', 2026, w) == 200
    with pytest.raises(ValueError):
        G.complex_amortization(1000, 0.2, 'IV', 'ordinary', 2026, w)
