"""Правки ядра p40: nk/subsoil/rent_export.py, nk/subsoil/royalty.py (НК ст. 748-752, 790-796, ст. 64 п. 2)."""
from datetime import date

import pytest

from nk.subsoil import rent_export as R
from nk.subsoil import royalty as Y


# --- rent_export._second_month_day (НК ст. 750-752, ст. 64 п. 2) ---

def test_second_month_day_quarter_range():
    assert R._second_month_day(2026, 4, 25) == date(2027, 2, 25)                   # IV кв.: 25.02 следующего года (четверг)
    assert R._second_month_day(2026, 1, 25) == date(2026, 5, 25)
    for q in (0, 5):
        with pytest.raises(ValueError):
            R._second_month_day(2026, q, 25)


def test_second_month_day_transfer():
    assert R._second_month_day(2026, 1, 15) == date(2026, 5, 15)                   # 15.05.2026 пятница
    assert R._second_month_day(2026, 2, 15) == date(2026, 8, 17)                   # 15.08.2026 суббота -> понедельник
    assert R._second_month_day(2026, 3, 15) == date(2026, 11, 16)                  # 15.11.2026 воскресенье -> понедельник
    assert R._second_month_day(2026, 3, 25) == date(2026, 11, 25)                  # среда
    assert R._second_month_day(2026, 3, 15, reading_2421='A') == date(2026, 11, 15)
    with pytest.raises(ValueError):
        R._second_month_day(2026, 3, 15, reading_2421='b')


# --- rent_export.payment_due (НК ст. 751) ---

def test_rent_payment_due():
    assert R.payment_due(2026, 3) == date(2026, 11, 25)
    assert R.payment_due(2028, 3) == date(2028, 11, 27)                            # 25.11.2028 суббота
    assert R.payment_due(2028, 4) == date(2029, 2, 26)                             # 25.02.2029 воскресенье
    assert R.payment_due(2028, 3, reading_2421='A') == date(2028, 11, 25)
    with pytest.raises(ValueError):
        R.payment_due(2026, 5)


# --- rent_export.tax (НК ст. 748 п. 1, ст. 749) ---

def test_rent_tax_crude_products_by_crude_price():
    # сырая нефть по 45 долл.: ставка 7% (до 50 включительно)
    assert R.tax(1_000_000, 45) == pytest.approx(1_000_000 * 7 / 100)
    # нефтепродукт сырой по 45 долл. при мировой цене сырой нефти 38: ставка по цене сырой нефти, до 40: 0%
    assert R.tax(1_000_000, 45, product='crude_products', crude_price_usd_bbl=38) == 0
    with pytest.raises(ValueError):
        R.tax(1_000_000, 45, product='crude_products')
    with pytest.raises(ValueError):
        R.tax(1_000_000, 45, product='oil')


# --- royalty.payment_due (НК ст. 795, 796, ст. 848 п. 1 пп. 2), ст. 64 п. 2) ---

def test_royalty_payment_due():
    assert Y.payment_due(2027, 4) == date(2028, 2, 25)                             # пятница
    assert Y.payment_due(2028, 4) == date(2029, 2, 26)                             # 25.02.2029 воскресенье
    assert Y.payment_due(2028, 2) == date(2028, 8, 25)                             # пятница
    assert Y.payment_due(2028, 3) == date(2028, 11, 27)                            # 25.11.2028 суббота
    assert Y.payment_due(2028, 3, reading_2421='A') == date(2028, 11, 25)
    assert Y.payment_due(2027, 1) == date(2027, 5, 25)
    assert Y.payment_due(2026, 1) is None                                          # глава 90 с 01.01.2027
    for q in (0, 5):
        with pytest.raises(ValueError):
            Y.payment_due(2027, q)


# --- royalty.royalty (НК ст. 790-794) ---

def test_royalty_license_and_payer_conditions():
    f = Y.royalty
    assert f('crushed_ore_waste', 1_000_000, 2027) == pytest.approx(130_000)       # 13% (ст. 794 строка 1)
    assert f('crushed_ore_waste', 1_000_000, 2027, technogenic_from_791_license=False) == 0   # ст. 790 п. 2
    assert f('crushed_ore_waste', 1_000_000, 2027, technogenic_from_791_license=True) == pytest.approx(130_000)
    assert f('crushed_ore_waste', 1_000_000, 2027, within_license_period=False) == 0          # ст. 790 п. 1 ч. 2
    assert f('crushed_ore_waste', 1_000_000, 2027, artisan_license=True) == 0                 # ст. 791 п. 2 пп. 1)
    assert f('crushed_ore_waste', 1_000_000, 2027, uranium_production_contract=True) == 0     # ст. 791 п. 2 пп. 2)


def test_royalty_associated_minerals():
    # ст. 792 ч. 2: (1 000 000 + 500 000) x 13% = 195 000
    assert Y.royalty('crushed_ore_waste', 1_000_000, 2027, associated_value=500_000) == pytest.approx(195_000)


def test_royalty_unprocessed_ore_no_rate():
    with pytest.raises(ValueError):
        Y.royalty('crushed_ore_waste', 1_000_000, 2027, ore_processed=False)
    with pytest.raises(ValueError):
        Y.royalty('ore', 1_000_000, 2027)


def test_royalty_negative_correction():
    # ст. 793 п. 4: возврат прошлого квартала в периоде без продаж: стоимость -1 000 000, роялти -130 000
    assert Y.royalty('crushed_ore_waste', -1_000_000, 2027) == pytest.approx(-130_000)
    assert Y.royalty('crushed_ore_waste', -1_000_000, 2026) == 0
