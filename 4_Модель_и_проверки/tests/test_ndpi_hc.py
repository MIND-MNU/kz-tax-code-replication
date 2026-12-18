import re
from pathlib import Path
import pytest
from nk.subsoil.ndpi_hc import *
from nk.subsoil.ndpi_tables import PRICES, ROWS


def test_table_matches_source():
    t = (Path(__file__).resolve().parent.parent / 'sources/nk/st_0778.txt').read_text(encoding='utf-8')
    assert len(PRICES) == 19 and len(ROWS) == 10 and all(len(v) == 19 for _, v in ROWS)
    flat = re.findall(r'^(\d+)%$', t, flags=re.M)
    assert [int(x) for x in flat] == [x for _, v in ROWS for x in v]


def test_payer():
    assert is_payer(2026) and not is_payer(2026, royalty_paid=True) and is_payer(2027, royalty_paid=True)
    assert not is_payer(2026, ndpi_not_paid=False) and not is_payer(2026, only_artisan_license=True)


def test_test_volume():
    assert excluded_test_volume(1000, 50, 20) == 980
    assert excluded_test_volume(1000, 50, 20, sold_or_processed=True) == 1000
    assert excluded_test_volume(1000, 10, 20) == 990


def test_rates_2026():
    assert oil_rate_2026(250_000) == 0.05 and oil_rate_2026(250_001) == 0.07 and oil_rate_2026(10_000_001) == 0.18
    assert oil_rate_2026(900_000) == 0.08


def test_rates_2027():
    assert oil_rate_2027(250_000, 20) == 0.19 and oil_rate_2027(250_001, 50) == 0.28
    assert oil_rate_2027(300_000, 60) == 0.32 and oil_rate_2027(300_000, 61) == 0.35            # ceil: столбец 70
    assert oil_rate_2027(300_000, 61, 'floor') == 0.32
    assert oil_rate_2027(300_000, 65, 'interp') == pytest.approx(0.335)
    assert oil_rate_2027(20_000_000, 70) == 0.46
    # Н2-4-16: ставка на 200 долларов ниже, чем на 190
    assert oil_rate_2027(300_000, 200) < oil_rate_2027(300_000, 190)
    assert oil_rate_2027(300_000, 10) == oil_rate_2027(300_000, 20)


def test_gas_domestic():
    assert gas_rate_domestic(1e9) == 0.005 and gas_rate_domestic(1.5e9) == 0.01 and gas_rate_domestic(2.1e9) == 0.015


def test_split():
    p = split_volume(1000, refinery_sale=200, tolling=100, own_needs=50, in_kind=100)
    assert p['commodity'] == 550
    p = split_volume(1000, refinery_sale=200, tolling=100, documents_ok=False)
    assert p['commodity'] == 1000
    p = split_volume(1000, reinjected_for_recovery=300, flare=100)
    assert p['commodity'] == 600 and p['reinjected_not_taxed'] == 300


def test_world_price_and_grade():
    assert world_price([(60, 62), (64, 66)], 500) == pytest.approx(63 * 500)
    assert world_price([(60, 62)], 500, 7.5) == pytest.approx(61 * 500 * 7.5)
    with pytest.raises(ValueError):
        world_price([], 500)
    assert choose_grade('urals', 70, 65) == 70 and choose_grade('brent', 70, 65) == 65 and choose_grade('x', 70, 65) == 70
    assert gas_cost_from_oil(100_000) == pytest.approx(85_700)


def test_ndpi_oil_2026_domestic_coef():
    p = split_volume(1000, refinery_sale=200, own_needs=100)
    v = value_of_parts(p, world_price_per_unit=100, refinery_price=90, cost_per_unit=40)
    assert v['commodity'] == 70_000 and v['refinery_sale'] == 18_000 and v['own_needs'] == 4_800
    # ставка 8% (добыча 900 тыс. т): 0,08 x (70 000 + 0,5 x 22 000)
    assert ndpi_oil(v, 900_000, 2026) == pytest.approx(0.08 * (70_000 + 0.5 * 22_800))
    assert ndpi_oil(v, 900_000, 2027, 60, equalizing_coef=0.5) == pytest.approx(oil_rate_2027(900_000, 60) * (70_000 + 11_400))


def test_gas():
    p = split_volume(1000, gas_domestic_or_own=400, flare=100)
    v = value_of_parts(p, 0, gas_domestic_avg_price=10, flare_max_wholesale_price=8)
    assert ndpi_gas(v, 0.5e9) == pytest.approx(0.005 * 4000 + 0.10 * 800)
    # Р2-4-12 вариант Б: собственные нужды 100 из 400 по 10%
    assert ndpi_gas(v, 0.5e9, 'B', 1000.0) == pytest.approx(0.005 * 3000 + 0.10 * 1000 + 0.10 * 800)


def test_adjustment():
    r = plan_rate_adjustment(600e6, 200e6, 900_000, 1_100_000)
    assert r['rate_plan'] == 0.08 and r['rate_fact'] == 0.09
    assert r['correction'] == pytest.approx(6e6) and r['tax_q4'] == pytest.approx(18e6)
    assert plan_rate_adjustment(1, 1, 900_000, 950_000)['correction'] == 0
    assert in_kind_allowed(True, True) and not in_kind_allowed(True, False)


def test_gas_commodity_key_and_royalty_payer_2027():
    from datetime import date
    from nk.subsoil.ndpi_hc import is_payer
    p = split_volume(1000e6, gas_domestic_or_own=300e6)
    v = value_of_parts(p, 10, gas_domestic_avg_price=10)
    assert ndpi_gas(v, 1e9) == pytest.approx(0.005 * 3e9 + 0.10 * 7e9) and round(ndpi_gas(v, 1e9)) == 715_000_000
    assert not is_payer(2027, royalty_regime_art791=True)
    assert not is_payer(2027, license_date=date(2027, 3, 1), territory_granted_before_2027=False)
    assert is_payer(2027, license_date=date(2025, 3, 1), territory_granted_before_2027=True) and is_payer(2027, license_date=date(2027, 3, 1), territory_granted_before_2027=True)


def test_weighted_barrel_k():
    from nk.subsoil.ndpi_hc import weighted_barrel_k
    assert weighted_barrel_k([(600, 7.3), (400, 7.5)]) == 7.38 and weighted_barrel_k([]) == 0.0
