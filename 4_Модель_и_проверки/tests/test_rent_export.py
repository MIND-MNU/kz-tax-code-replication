from datetime import date
import pytest
from nk.subsoil.rent_export import *


def test_rate_cliff():
    assert rate_for_price(40) == 0 and rate_for_price(40.01) == 0.07
    assert rate_for_price(20) == 0 and rate_for_price(70) == 0.14 and rate_for_price(70.01) == 0.16
    assert rate_for_price(190) == 0.32 and rate_for_price(250) == 0.32
    assert rate_for_price(100) == 0.19 and rate_for_price(180) == 0.30


def test_cliff_money():
    # 1 000 000 баррелей по 40,01 и по 40,00 долл.: у порога налог скачет с 0 до 2 800 700 долл.
    assert tax(1_000_000 * 40.00, 40.00) == 0
    assert tax(1_000_000 * 40.01, 40.01) == pytest.approx(1_000_000 * 40.01 * 0.07)


def test_marginal_variant():
    assert effective_marginal_rate(40) == 0
    assert effective_marginal_rate(50) == pytest.approx(0.07 * 10 / 50)
    assert effective_marginal_rate(60) == pytest.approx((0.07 * 10 + 0.11 * 10) / 60)
    assert effective_marginal_rate(250) > effective_marginal_rate(200)
    assert tax(1000, 60, marginal=True) < tax(1000, 60)


def test_barrel_coefficient():
    assert weighted_barrel_coefficient([(100, 7.3), (300, 7.5)]) == 7.45
    assert weighted_barrel_coefficient([(1, 7.12345), (1, 7.0)]) == round((7.12345 + 7.0) / 2, 4)
    assert weighted_barrel_coefficient([]) == 0.0


def test_value():
    r = rent_export_tax(1000, 60, 500, k_barrel=7.5)
    assert r['value'] == 1000 * 7.5 * 60 * 500 and r['tax'] == pytest.approx(r['value'] * 0.11)
    assert rent_export_tax(400, 60, 500, batches=[(100, 7.3), (300, 7.5)])['k'] == 7.45


def test_payer_suspension():
    assert is_payer(True, 2026, ndpi_hydrocarbons_payer=True, all_export_own_production=True)         # 2026: плательщик НДПИ платит рентный налог
    assert not is_payer(True, 2026, ant_payer=True, all_export_own_production=True)
    assert is_payer(True, 2026, ant_payer=True)       # Г2-8: плательщик АНН экспортирует и купленную нефть: остаётся плательщиком
    assert is_payer(True, 2027, ndpi_hydrocarbons_payer=True)
    assert not is_payer(True, 2027, ndpi_hydrocarbons_payer=True, all_export_own_production=True)
    assert not is_payer(False, 2026)
    assert is_payer(True, 2027)


def test_volume():
    assert taxable_volume(1000, stable_contract_volume=200, in_kind_sold_for_state=100) == 700
    assert taxable_volume(1000, ndpi_or_ant_own_volume=300, ndpi_hydrocarbons_payer=True, year=2026) == 1000
    assert taxable_volume(1000, ndpi_or_ant_own_volume=300, ndpi_hydrocarbons_payer=True, year=2027) == 700
    assert taxable_volume(1000, ndpi_or_ant_own_volume=300, ant_payer=True, year=2026) == 700
    assert taxable_volume(100, stable_contract_volume=500) == 0


def test_export_defs_and_dates():
    assert is_export(True) and is_export(False, True) and is_export(False, False, True) and not is_export()
    assert volume_source(True) == 'акт приёма-сдачи' and 'графа 35' in volume_source(False)
    assert in_kind_allowed(True, True, 'crude_oil') and not in_kind_allowed(True, True, 'products')
    assert not in_kind_allowed(True, False, 'crude_oil')
    assert period(2026, 1) == (date(2026, 1, 1), date(2026, 3, 31))
    assert payment_due(2026, 1) == date(2026, 5, 25) and payment_due(2026, 4) == date(2027, 2, 25)
    # было 15.11.2026; по норме 15.11.2026 воскресенье, срок переносится на понедельник 16.11.2026 (ст. 64 п. 2 ч. 2, Р2-4-21 вариант Б)
    assert return_due(2026, 3) == date(2026, 11, 16) and return_due(2026, 4) == date(2027, 2, 15)
    assert return_due(2026, 3, reading_2421='A') == date(2026, 11, 15)
    assert period_of_obligation(date(2026, 3, 30), date(2026, 4, 2)) == (2026, 1)


def test_g29_delivery_period_from_declarations():
    from nk.subsoil.rent_export import delivery_shares
    t, f = date(2026, 3, 30), date(2026, 5, 5)
    assert period_of_obligation(t, f, date(2026, 4, 1), date(2026, 4, 30)) == (2026, 2)
    assert period_of_obligation(t, f) == (2026, 1)
    assert period_of_obligation(t, f, date(2026, 3, 15), date(2026, 4, 14)) == (2026, 1)
    sh = period_of_obligation(t, f, date(2026, 3, 15), date(2026, 4, 14), reading='B')
    assert sh == delivery_shares(date(2026, 3, 15), date(2026, 4, 14)) and sh[(2026, 1)] == pytest.approx(17 / 31) and sh[(2026, 2)] == pytest.approx(14 / 31)
    with pytest.raises(ValueError):
        period_of_obligation(t, f, reading='C')
