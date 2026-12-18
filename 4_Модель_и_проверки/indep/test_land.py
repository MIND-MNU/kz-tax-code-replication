import pytest
from indep.land import *


def test_land():
    assert land_tax_settlement("Алматы", 1000) == pytest.approx(28950)
    assert land_tax_settlement("Астана", 600, housing=True) == pytest.approx(576)
    assert land_tax_settlement("село", 1000, months=6) == pytest.approx(240)


def test_agri():
    from indep.land import agri_base_rate, land_tax_agri
    assert agri_base_rate(1) == 2.4
    assert agri_base_rate(100) == 965.0
    assert agri_base_rate(101) == 1013.3
    assert agri_base_rate(100, "desert") == 241.25
    assert agri_base_rate(150, "desert") == 250.9
    assert land_tax_agri(100, 50) == pytest.approx(19300)


def test_industry_and_adjust():
    from indep.land import industry_base_rate_outside, adjusted_rate
    assert industry_base_rate_outside(0) == 48.25
    assert industry_base_rate_outside(51) == 2634.45
    assert industry_base_rate_outside(150) == 5790
    assert adjusted_rate(100, 1.5) == 150
    assert adjusted_rate(100, 0.5) == 50
    assert adjusted_rate(100, zero=True) == 0
    with pytest.raises(ValueError):
        adjusted_rate(100, 1.6)


def test_art581():
    from indep.land import special_land_rate, land_tax_agri_violation, land_tax_agri
    assert special_land_rate("gas_station", "Алматы") == pytest.approx(289.5)
    assert special_land_rate("casino", "Тараз") == pytest.approx(91.7)
    assert special_land_rate("parking", "Актобе", 10) == pytest.approx(67.5)
    with pytest.raises(ValueError):
        special_land_rate("parking", "Актобе", 11)
    assert land_tax_agri_violation(100, 50) == pytest.approx(40 * land_tax_agri(100, 50))


def test_person_land():
    from indep.land import yard_plot_tax_person, lph_land_tax_person, adjusted_rate_industry_inside
    assert yard_plot_tax_person(1000, True) == pytest.approx(200)
    assert yard_plot_tax_person(1500, True) == pytest.approx(200 + 3000)
    assert yard_plot_tax_person(1500, True, reduced_above=True) == pytest.approx(300)
    assert yard_plot_tax_person(6000, False) == pytest.approx(1000 + 1000)
    assert lph_land_tax_person(0.5) == pytest.approx(1000)
    assert lph_land_tax_person(1.0) == pytest.approx(1000 + 5000)
    assert adjusted_rate_industry_inside(100, 0.7) == pytest.approx(70)
    with pytest.raises(ValueError):
        adjusted_rate_industry_inside(100, 0.69)
