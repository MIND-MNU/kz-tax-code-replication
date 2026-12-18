"""Пачка p39: НДПИ на углеводороды (nk/subsoil/ndpi_hc.py::split_volume, value_of_parts, ndpi_gas)."""
import pytest

from nk.subsoil.ndpi_hc import ndpi_gas, split_volume, value_of_parts


# --- split_volume: НК ст. 774 ---
def test_split_keeps_defaults():
    assert split_volume(1000, gas_domestic_or_own=300)['commodity'] == 700
    assert split_volume(1000, flare=40)['commodity'] == 960
    assert split_volume(1000, 600)['commodity'] == 400
    assert split_volume(1000, reinjected_for_recovery=100)['commodity'] == 900
    assert split_volume(1000, 300, 200, documents_ok=True)['commodity'] == 500


def test_split_parts_exceed_total_value_error():
    # ст. 774 п. 2 «подразделяется на»: 600 + 500 > 1 000
    with pytest.raises(ValueError):
        split_volume(1000, 600, 500)


def test_split_gas_own_documents():
    # ст. 774 п. 2 пп. 5) ч. 3: без утверждённых документов 300 остаются в товарных: 1 000
    assert split_volume(1000, gas_domestic_or_own=300, gas_own_documents_ok=False)['commodity'] == 1000


def test_split_gas_own_and_lpg_approved_cap():
    # ст. 774 п. 3: 300 при утверждённых 200: 1 000 - 200 = 800; СУГ 150 при утверждённых 100: 1 000 - 100 = 900
    assert split_volume(1000, gas_domestic_or_own=300, gas_own_approved=200)['commodity'] == 800
    assert split_volume(1000, lpg_gas=150, lpg_approved=100)['commodity'] == 900


def test_split_flare_conditions():
    # пп. 8): не в случаях законодательства: 1 000; п. 4: сверх разрешённых 30: 970; в период добычи: 1 000
    assert split_volume(1000, flare=40, flare_lawful=False)['commodity'] == 1000
    assert split_volume(1000, flare=40, flare_permitted=30)['commodity'] == 970
    assert split_volume(1000, flare=40, flare_exploration_period=False)['commodity'] == 1000


def test_split_price_documents_only_sub1():
    # п. 5: нет документов о покупной цене: пп. 1) 300 в товарные, пп. 2) 200 остаются: 1 000 - 200 = 800
    assert split_volume(1000, 300, 200, documents_ok=True, price_documents_ok=False)['commodity'] == 800


def test_split_reinjection_project_cap():
    # п. 6: закачано 100 при проектных 60: 1 000 - 60 = 940
    p = split_volume(1000, reinjected_for_recovery=100, reinjection_project=60)
    assert p['commodity'] == 940 and p['reinjected_not_taxed'] == 60


def test_split_r3_9_a121():
    # добыто 10 000, на НПЗ 4 000 в периоде и 6 000 в следующем: А 0, Б 6 000
    assert split_volume(10000, refinery_sale=10000, refinery_sale_later=6000)['commodity'] == 0
    assert split_volume(10000, refinery_sale=10000, refinery_sale_later=6000, reading_a121='B')['commodity'] == 6000
    with pytest.raises(ValueError):
        split_volume(10000, refinery_sale=10000, reading_a121='Б')


def test_split_r3_9_a120():
    # субъект промышленно-инновационной деятельности, собственные нужды 300: А в пп. 7) 300, Б в пп. 5) (0 в пп. 7))
    a = split_volume(1000, gas_domestic_or_own=300, industrial_innovative_subject=True)
    b = split_volume(1000, gas_domestic_or_own=300, industrial_innovative_subject=True, reading_a120='B')
    assert a['industrial_innovative'] == 300 and a['gas_domestic_or_own'] == 0
    assert b['industrial_innovative'] == 0 and b['gas_domestic_or_own'] == 300
    assert split_volume(1000, gas_domestic_or_own=300)['industrial_innovative'] == 0


# --- value_of_parts: НК ст. 776 п. 5, 780 п. 7 ---
def test_value_domestic_price_floor():
    # ст. 780 п. 7: цена 20 000 ниже 20 000 x 1,2 = 24 000: 1 000 x 24 000 = 24 000 000; цена 30 000 выше: 30 000 000
    p = split_volume(1000, gas_domestic_or_own=1000)
    assert value_of_parts(p, 0, gas_domestic_avg_price=20_000, gas_cost=20_000)['gas_domestic_or_own'] == pytest.approx(24_000_000)
    assert value_of_parts(p, 0, gas_domestic_avg_price=30_000, gas_cost=20_000)['gas_domestic_or_own'] == pytest.approx(30_000_000)


def test_value_own_needs_gas_at_cost():
    # ст. 776 п. 5 пп. 2): собственные нужды 1 000 x 20 000 x 1,2 = 24 000 000
    p = split_volume(1000, gas_domestic_or_own=1000)
    assert value_of_parts(p, 0, gas_domestic_avg_price=30_000, gas_cost=20_000, gas_own_volume=1000)['gas_domestic_or_own'] == pytest.approx(24_000_000)


def test_value_flare_last_set_price():
    # ст. 776 п. 5 пп. 2) ч. 2: цена в периоде не установлена, последняя 30 000: 10 x 30 000 = 300 000
    p = split_volume(10, flare=10)
    assert value_of_parts(p, 40_000, flare_max_wholesale_price=25_000)['flare'] == pytest.approx(250_000)
    assert value_of_parts(p, 40_000, flare_max_wholesale_price=25_000, flare_price_set_in_period=False,
                          flare_last_set_price=30_000)['flare'] == pytest.approx(300_000)


def test_value_lpg_associated_gas_cost():
    # ст. 776 п. 5 пп. 2): нефть 30 000 за тонну x 0,857 = 25 710; 10 x 25 710 x 1,2 = 308 520
    p = split_volume(10, lpg_gas=10)
    assert value_of_parts(p, 0, gas_cost=20_000)['lpg_gas'] == pytest.approx(240_000)
    assert value_of_parts(p, 0, gas_cost=20_000, oil_cost_per_tonne=30_000)['lpg_gas'] == pytest.approx(308_520)


# --- ndpi_gas: защита переключателя Р2-4-12 ---
def test_ndpi_gas_reading_value_error():
    v = {'gas_domestic_or_own': 1e9, 'lpg_gas': 0.0, 'industrial_innovative': 0.0, 'flare': 0.0, 'commodity_gas': 0.0}
    # ст. 778 п. 1: до 1,0 млрд куб. м включительно 0,5%: 1e9 x 0,005
    assert ndpi_gas(v, 1_000_000_000, own_needs_reading='B', own_needs_value=0.0) == pytest.approx(1e9 * 0.005)
    with pytest.raises(ValueError):
        ndpi_gas(v, 1_000_000_000, own_needs_reading='C', own_needs_value=400_000_000.0)
