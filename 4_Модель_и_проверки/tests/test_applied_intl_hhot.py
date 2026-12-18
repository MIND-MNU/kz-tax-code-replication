import math
from nk.applied.intl import hhot, taxing_wages as tw

AW = tw.aw_month_bns_2025()


def test_grid_marginal_below_70():
    """Налоговая часть (без АСП): выше 70% нигде нет."""
    assert all(r['предельный клин %'] < 70 for r in hhot.grid(AW))


def test_asp_band_marginal_100():
    """В полосе АСП (СК ст. 126 п. 1: изъятие 100% прироста дохода на человека) предельный клин равен 100%, вне полосы равен налоговому."""
    rows = hhot.grid_asp(AW)
    band = [r for r in rows if r['АСП за год'] > 0]
    assert band and all(abs(r['предельный клин с АСП %'] - 100) < 1e-6 for r in band)
    assert all(r['предельный клин с АСП %'] < 70 for r in rows if r['АСП за год'] == 0)
    assert any(r['тип'].startswith('пара, один') and r['AW основного %'] == 50 for r in band)


def test_asp_zero_above_line_and_child_supplement():
    assert hhot.asp(12 * 100000 * 2, 2, 0) == 0.0
    assert hhot.asp(0.0, 1, 1) == 12 * (hhot.POVERTY_LINE + 1.5 * hhot.MRP)


def test_participation_in_asp_band():
    r = hhot.participation_asp(AW, 0.2, 0.25)
    assert r['ставка участия с АСП'] == 1.0 and r['ставка участия без АСП'] < 0.2


def test_children_do_not_matter():
    g = {(r['тип'], r['AW основного %']): r for r in hhot.grid(AW)}
    for p in (50, 100, 200):
        assert g[('одинокий', p)]['средний клин %'] == g[('одинокий родитель, 2 ребёнка', p)]['средний клин %']


def test_participation_rate_is_wedge_on_second_earner():
    r = hhot.participation_second_earner(AW, 1.0, 1.0)
    solo = tw.wedge(tw.Family('x', 'S_C0', 1.0, None, 0, False), AW)
    assert math.isclose(r['ставка участия'], (solo['gross'] - solo['net']) / solo['gross'], rel_tol=1e-9)


def test_asp_variant_b_gross_base():
    rows = {(r['тип'], r['AW основного %']): r for r in hhot.grid_asp(AW, base='B')}
    k = 'пара, один работает, 2 ребёнка'
    assert [rows[(k, p)]['предельный клин с АСП %'] for p in (10, 20, 30, 40)] == [111.65, 111.082, 110.32, 117.888]
    assert rows[(k, 50)]['АСП за год'] == 0
    r = hhot.participation_asp(AW, 0.2, 0.25, base='B')
    assert r['прирост с АСП'] == -249979 and round(r['ставка участия с АСП'], 3) == 1.203
    assert hhot.participation_asp(AW, 0.2, 0.25)['ставка участия с АСП'] == 1.0
