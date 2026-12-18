from datetime import date
import pytest
from nk.subsoil.royalty import *


def test_payer():
    assert is_payer(date(2027, 1, 1), False)
    assert not is_payer(date(2026, 12, 31), False)          # Н2-4-22
    assert not is_payer(date(2027, 1, 1), True)
    assert not is_payer(date(2027, 1, 1), False, artisan_license=True)
    assert not is_payer(date(2027, 1, 1), False, uranium_production_contract=True)
    assert not is_payer(date(2027, 1, 1), False, year=2026)
    assert not is_payer(date(2027, 1, 1), False, sells_minerals=False)


def test_lab_value_rates():
    assert confirmed_by_lab(True, True) and not confirmed_by_lab(False, True) and not confirmed_by_lab(True, False)
    assert product_value(100, 10, 90) == 1080 and product_value(120, 10, 90) == 1200
    assert product_value(1, 10, 1, exchange_price=130) == 1300
    assert royalty('crushed_ore_waste', 1000) == 130 and royalty('concentrates_primary', 1000) == 100 and royalty('metals_alloys_chemmet', 1000) == 70
    assert royalty('crushed_ore_waste', 1000, year=2026) == 0
    assert correction_period((2027, 2)) == (2027, 2)
    assert payment_due(2027, 4) == date(2028, 2, 25) and return_due(2027, 1, reading_64='A') == date(2027, 5, 15)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert return_due(2027, 1) == date(2027, 5, 17)   # 15.05.2027 суббота
    v = vs_ndpi(1000, 'metals_alloys_chemmet', 0.0855)
    assert v['royalty'] == 70 and v['ndpi'] == pytest.approx(85.5) and v['diff'] == pytest.approx(-15.5)


def test_r39_a132_nizhnii_predel_po_operacii_ili_za_period():
    """Р3.9-A132: две операции по 1 единице, себестоимость 100 000 000, цены 100 000 000 и 200 000 000: база А 320 000 000, база Б 300 000 000, роялти 10% 32 000 000 и 30 000 000."""
    ops = [(100_000_000, 1, 100_000_000), (200_000_000, 1, 100_000_000)]
    a = base_period(ops, floor='operation')
    b = base_period(ops, floor='period')
    assert (a, b) == (320_000_000, 300_000_000)
    assert (royalty('concentrates_primary', a), royalty('concentrates_primary', b)) == (32_000_000, 30_000_000)
    # одна операция: оба варианта совпадают
    assert base_period(ops[:1], 'operation') == base_period(ops[:1], 'period') == 120_000_000
