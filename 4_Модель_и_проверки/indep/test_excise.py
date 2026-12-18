import pytest
from indep.excise import *
from indep.constants import MRP


def test_rates_by_year():
    assert rate(14, 2026) == 18051 and rate(14, 2027) == 21163 and rate(14, 2029) == 23279 and rate(14, 2031) == 25607
    assert rate(27, 2028) == 180 and rate(18, 2030) == 22791


def test_amounts():
    assert amount(12, 1000) == 99_000
    assert amount(8, 100) == 280_500
    assert amount(14, 50_000) == 18051 * 50


def test_engine():
    assert engine_excise(3000) == 0
    assert engine_excise(3001) == 300_100
    assert engine_excise(3500, whole_volume=False) == 50_000


def test_luxury_boundary():
    t = 18000 * MRP
    assert luxury_excise(t) == pytest.approx(0.1 * t)
    assert luxury_excise(t - 1) == 0
    assert luxury_excise(24000 * MRP - 1, "vessel") == 0


def test_import_adv():
    assert import_adv("alcohol", 500_000) == 0
    assert import_adv("alcohol", 600_000) == pytest.approx(60_000)
    assert import_adv("cigar", 10_001) == pytest.approx(1000.1)
    assert import_adv("alcohol", 9_000_000, personal=True) == 0


def test_vehicle_and_payer():
    assert is_excise_vehicle(3500)
    assert not is_excise_vehicle(3000)
    assert not is_excise_vehicle(3500, adapted_disabled=True)
    assert not is_excise_vehicle(4000, passengers=20, minibus_bus_trolley=True)
    assert is_payer(producer=True) and not is_payer(individual=True, importer=True)
    assert is_payer(individual=True, importer=True, eaeu_business_import=True)
