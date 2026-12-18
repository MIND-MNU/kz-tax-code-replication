import math

import pytest

from nk.applied.intl import taxing_wages as tw

AW = tw.aw_month_bns_2025()


def test_aw_from_bns_is_410770():
    assert AW == 410770.0


@pytest.mark.parametrize('fam', tw.FAMILIES, ids=lambda f: f.code)
def test_oecd_identity_reproduces_published_wedge_for_all_countries(fam):
    """Метод воспроизводит опубликованный AV_TW ОЭСР (38 стран) из GEBT, NIAT и взносов работодателя."""
    d = tw.load_oecd()
    for c in tw.COUNTRIES_OECD:
        got = tw.oecd_identity_wedge(d, c, fam.code)
        pub = tw.oecd_value(d, c, 'AV_TW', 'PT_COS_LB', fam.code)
        assert math.isclose(got, pub, abs_tol=1e-4), (c, fam.code, got, pub)


def test_kz_single_100_hand_calc():
    """Ручной пересчёт 100% AW: ОПВ 10%, ВОСМС 2%, ОПВР 3,5%, СО 5% от (зарплата - ОПВ) не выше 7 МЗП, ООСМС 3%, СН 6% от (зарплата - ОПВ - ВОСМС), ИПН 10% с вычетом 30 МРП."""
    g = AW
    w = tw.wedge(tw.FAMILIES[1], AW)
    gy = g * 12
    assert math.isclose(w['employee_ssc'], gy * 0.12, rel_tol=1e-9)
    so = 0.05 * min(0.9 * g, 7 * 85000) * 12
    assert math.isclose(w['employer_ssc'], gy * (0.035 + 0.03) + so, rel_tol=1e-9)
    assert math.isclose(w['payroll_tax'], 0.06 * 0.88 * gy, rel_tol=1e-9)
    ipn_base = gy - gy * 0.12 - 360 * 4325
    assert math.isclose(w['ипн'], 0.10 * ipn_base, rel_tol=1e-9)
    assert math.isclose(w['avg_wedge'], w['wedge_total'] / w['labour_cost'])


def test_children_do_not_change_kz_wedge():
    """Нет вычетов на детей в ИПН (ст. 404) и семейных пособий у среднего дохода: одинокий родитель = одинокий без детей."""
    a = tw.wedge(tw.FAMILIES[3], AW)
    b = tw.wedge(tw.FAMILIES[0], AW)
    assert a['avg_wedge'] == b['avg_wedge'] and a['cash'] == 0.0
    assert tw.wedge(tw.FAMILIES[4], AW)['avg_wedge'] == tw.wedge(tw.FAMILIES[1], AW)['avg_wedge']


def test_couple_is_sum_of_individuals():
    c = tw.wedge(tw.FAMILIES[5], AW)
    p, s = tw.wedge(tw.FAMILIES[1], AW), tw.wedge(tw.FAMILIES[0], AW)
    assert math.isclose(c['wedge_total'], p['wedge_total'] + s['wedge_total'], rel_tol=1e-9)
    assert math.isclose(c['labour_cost'], p['labour_cost'] + s['labour_cost'], rel_tol=1e-9)


def test_no_marginal_wedge_above_70_percent_50_to_250_aw():
    for p in range(50, 251, 5):
        fam = tw.Family('x', 'S_C0', p / 100.0, None, 0, False)
        assert tw.marginal(fam, AW) < 0.70


def test_marginal_drops_at_so_cap():
    """Предельный клин падает выше потолка СО (7 МЗП от зарплаты минус ОПВ, около 161% AW)."""
    lo = tw.marginal(tw.Family('x', 'S_C0', 1.55, None, 0, False), AW)
    hi = tw.marginal(tw.Family('x', 'S_C0', 1.70, None, 0, False), AW)
    assert hi < lo - 0.02
