"""Г3-4, Г3-5: год превышения предела упрощёнки смешанный; налог на имущество за фактические месяцы владения."""
import pytest
from nk.analysis import mnogoletka as m


def test_housing_property_by_months_art603():
    r = {x['план']: x['нагрузка'] for x in m.fam3_housing()}
    assert r['продажа 01.06.2027'] == pytest.approx(591_583.33, abs=0.01)
    assert r['продажа 01.06.2028'] == pytest.approx(367_350.0)
    assert r['продажа 01.06.2027'] - r['продажа 01.06.2028'] == pytest.approx(224_233.33, abs=0.01)


def test_mixed_year_has_no_cliff():
    lim = 600_000 * 4325
    below = m.mixed_year_ip_simpl_to_gen(lim * 1.0000001, 0.45)
    full_simpl = m.mixed_year_ip_simpl_to_gen(lim, 0.45)
    assert below == pytest.approx(full_simpl, rel=1e-3)         # на пределе нет скачка (общий порядок с даты превышения, НК ст. 716 п. 11)
    assert m.mixed_year_ip_simpl_to_gen(lim * 1.129, 0.45) < 1.5 * full_simpl


def test_plan_a_2029_not_cliff():
    a = [r for r in m.fam1_ip_growth(margin=0.45) if r['план'].startswith('А')]
    by = {r['год']: r['нагрузка'] for r in a}
    assert by[2029] / by[2028] < 1.3                              # +25,1%, не +54%
