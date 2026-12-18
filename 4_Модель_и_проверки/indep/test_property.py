import pytest
from indep.property import *
from indep.property import _SCALE
from indep.constants import *


def test_scale_continuity():
    # на каждой границе налог по обеим ступеням совпадает (проверка таблицы ст. 602)
    for (hi, base, rate, lo), nxt in zip(_SCALE, _SCALE[1:]):
        assert base + rate * (hi - lo) == pytest.approx(nxt[1], abs=1.0), hi


def test_person():
    assert property_tax_person(2_000_000) == pytest.approx(1000)
    assert property_tax_person(10_000_000) == pytest.approx(7600 + 0.002 * 2_000_000)
    assert property_tax_person(3_000_000, months=6) == pytest.approx((1000 + 0.0008 * 1_000_000) / 2)


def test_transport_car():
    assert transport_tax_year("car", 1000) == 4325
    # 1600 куб. см: градация свыше 1500 до 2000 - 3 МРП, плюс 7 тг за каждый куб. см свыше 1500
    assert transport_tax_year("car", 1600) == pytest.approx(3 * 4325 + 7 * 100)
    # 2000 куб. см (граница включительно): 3 МРП + 7*(2000-1500)
    assert transport_tax_year("car", 2000) == pytest.approx(3 * 4325 + 7 * 500)
    assert transport_tax_year("car", 1000, age_years=12) == pytest.approx(0.7 * 4325)
    assert transport_tax_year("car", 1000, age_years=25) == pytest.approx(0.5 * 4325)
    assert transport_tax_year("car", 1000, months=3) == pytest.approx(4325 / 4)


def test_transport_truck_agri():
    assert transport_tax_year("truck", 6) == 9 * 4325
    assert transport_tax_year("truck", 6, agri_reduction=True) == pytest.approx(0.3 * 9 * 4325)


def test_entity_property():
    assert avg_book_value([13] * 13) == 13
    assert property_tax_entity(100_000_000) == pytest.approx(1_500_000)
    assert property_tax_entity(100_000_000, "ip") == pytest.approx(500_000)


def test_transport_kfh_one_car_exempt_i2():
    """I2: НК ст. 563 п. 3 пп. 2): у КФХ на спецрежиме один легковой до 2500 куб. см включительно не облагается."""
    src = open("sources/nk/st_0563.txt", encoding="utf8").read()
    assert "по одному легковому автомобилю с объемом двигателя включительно до 2500 кубических сантиметров на одно крестьянское или фермерское хозяйство" in src
    one = transport_tax_year("car", 2000.0, age_years=5)
    assert transport_tax_kfh([("car", 2000.0, 5)]) == 0
    assert transport_tax_kfh([("car", 2000.0, 5)] * 4) == pytest.approx(3 * one)
    assert transport_tax_kfh([("car", 2500.0, 5)]) == 0                       # «включительно»
    assert transport_tax_kfh([("car", 2501.0, 5)]) == pytest.approx(transport_tax_year("car", 2501.0, age_years=5))
