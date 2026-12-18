import pytest
from datetime import date
from indep.nonres import *
from indep.constants import MRP


def test_flat():
    assert tax_at_source("other", 1000) == 200
    assert tax_at_source("insurance", 1000) == 150
    assert tax_at_source("reinsurance", 1000) == 50
    assert tax_at_source("carriage", 1000) == 50
    assert tax_at_source("gain_div_roy", 1000) == 150
    assert tax_at_source("debt_interest", 1000) == 100
    assert tax_at_source("gambling", 1000) == 100


def test_tiers():
    lim = 230_000 * MRP
    assert tax_at_source("dividend_25", lim) == pytest.approx(0.05 * lim)
    assert tax_at_source("dividend_25", lim + 1000) == pytest.approx(0.05 * lim + 150)
    lim8 = 8_500 * MRP
    assert tax_at_source("art693_p3", lim8 + 100) == pytest.approx(0.10 * lim8 + 15)


def test_haven_pe_treaty_astana():
    assert tax_at_source("gain_div_roy", 1000, haven=True) == 200
    assert tax_at_source("other", 1000, has_pe=True) == 0
    assert tax_at_source("gain_div_roy", 1000, treaty_rate=0.10) == 100
    assert tax_at_source("gain_div_roy", 1000, astana_art17=True, year=2028) == 50
    assert tax_at_source("gain_div_roy", 1000, astana_art17=True, year=2029) == 150


def test_deadline():
    assert month_end_plus_25(date(2026, 3, 10)) == date(2026, 4, 25)
    assert month_end_plus_25(date(2026, 2, 3)) == date(2026, 3, 25)


def test_haven_vs_treaty_reading():
    assert tax_at_source("other", 1000, haven=True, treaty_rate=0.05) == 50                          # по умолчанию договор выше (НК ст. 22 п. 5, Р3.3-6)
    assert tax_at_source("other", 1000, haven=True, treaty_rate=0.05, treaty_over_haven=False) == 200
    assert tax_at_source("dividend_25", 1_000_000, haven=True, treaty_rate=0.05) == 50_000
    assert tax_at_source("gain_div_roy", 1000, haven=True, astana_art17=True, astana_over_haven=False) == 200
    assert tax_at_source("gain_div_roy", 1000, haven=True, astana_art17=True) == 50


def test_treaty_is_a_right_i2():
    """I2: НК ст. 682 п. 1 ч. 2 «вправе применить ставки, установленные международным договором»: ставка договора выше
    ставки Кодекса не применяется (перестрахование 5% против договорных 10%: налог 50, а не 100)."""
    src = open("sources/nk/st_0682.txt", encoding="utf8").read()
    assert "Налогоплательщик вправе применить ставки, установленные международным договором" in src
    assert tax_at_source("reinsurance", 1000, treaty_rate=0.10) == 50
    assert tax_at_source("carriage", 1000, treaty_rate=0.10) == 50
    assert tax_at_source("other", 1000, treaty_rate=0.10) == 100            # договор ниже: применяется
    lim = 230_000 * MRP
    assert tax_at_source("dividend_25", lim, treaty_rate=0.10) == pytest.approx(0.05 * lim)
    assert tax_at_source("other", 1000, haven=True, treaty_rate=0.30) == 200   # договор выше 20% п. 2 не применяется


def test_royalty_not_astana_hub_v3_85():
    """В3-85 п. 7: НК ст. 682 п. 3 только прирост стоимости и дивиденды: роялти 10 000 000 даёт 1 500 000, а не 500 000."""
    assert tax_at_source("royalty_interest", 10_000_000, astana_art17=True, year=2028) == 1_500_000
    assert tax_at_source("gain_div_roy", 10_000_000, astana_art17=True, year=2028) == 500_000
