"""Б3-59: перепись находок «обрыв у порога» и носители порогов (nk/analysis/karta_obryvov.py)."""
import pandas as pd
from nk.analysis import karta_obryvov as ko


def test_census_complete():
    c = ko.census()
    assert len(c) == 56 and 'Н2-4-26' not in set(c.id) and {'Н2.3-7', 'Н2-4-37', 'Н2.3-31'} <= set(c.id) and {'Н-6', 'Н2-1', 'Н3.7-18', 'Н3.2-12', 'Н2-4-49', 'Н2.1-4', 'Н3.6-4', 'Н3.2-29'} <= set(c.id)
    assert set(c[c.type_removed].id) == {'Н3.5-14', 'Н3.5-16'}


def test_carriers_b3_59():
    d = ko.carriers().set_index(['id', 'threshold'])
    assert d.loc[('Н2-1, Н3.7-18', '2000 куб. см'), 'carriers_exact_hh'] == 416 and d.loc[('Н2-1, Н3.7-18', '2500 куб. см'), 'carriers_exact_hh'] == 247
    assert d.loc[('Н2-1, Н3.7-18', '2000 куб. см'), 'jump'].startswith('16 475 -> 25 957') and '+9 482' in d.loc[('Н2-1, Н3.7-18', '2000 куб. см'), 'jump']
    x = d.loc['Н-6'].iloc[0]
    assert x.carriers_exact_hh == 27 and d.loc['Н-6 (2 года)'].iloc[0].carriers_exact_hh == 39
    assert d.loc['Н2-8'].iloc[0].carriers_exact_subj == 31   # Б3-76: окно от базы 86 500 000, без упрощёнки


def test_farm_area_thresholds_b3_67():
    d = ko.carriers()
    x = d[d.id == 'Н3.7-47'].set_index('threshold')
    assert len(x) == 4 and x.iloc[0].carriers_exact_subj == 23 and x.iloc[1].carriers_exact_subj == 23 and x.iloc[3].carriers_exact_subj == 0


def test_self_employed_hh_carriers_b3_70():
    """Б3-70 п. 3: носители порога 300 МРП в домохозяйствах: 17 ровно (в окне ±10% 84); без работников 265 домохозяйств."""
    d = ko.carriers()
    x = d[d.id.str.startswith('Н-12')].iloc[0]
    assert x.carriers_exact_hh == 17 and 'в окне ±10% 84' in x.note
    z = d[(d.id == 'Н3.7-47') & d.norm.str.contains('718 п. 2 пп. 2')].iloc[0]
    assert z.carriers_exact_hh == 265


def test_first_worker_jump_b383():
    """Б3-83: скачок самозанятого при первом работнике считан (ст. 718 п. 2 пп. 2), ст. 723 п. 1, ст. 726): числа аудитора 2."""
    import pytest
    from nk import compare
    for R, a, b in ((1e6, 40_000, 264_400), (3e6, 120_000, 641_400), (6e6, 240_000, 1_211_400), (12e6, 431_400, 2_108_400), (15.57e6, 538_500, 2_608_200)):
        assert compare.self_form(R)['tax'] == pytest.approx(a) and compare.ip_simpl(R)['tax'] == pytest.approx(b)
    txt = open(__file__.replace('tests/test_karta_obryvov.py', 'reports/v3/karta_obryvov.md'), encoding='utf-8').read()
    assert 'скачок не посчитан' not in txt and '+224 400' in txt and '+2 069 700' in txt


def test_share_thresholds_b387():
    """Б3-87: пороги 90% доли дохода (соцсфера, Астана Хаб) и агент ЕП в карте обрывов, числа аудитора 2."""
    d = ko.carriers()
    x = d[d.id.str.startswith('Н3.2-29')]
    assert len(x) == 4 and (x.carriers_exact_hh == 0).all() and (x.carriers_exact_subj == 0).all()
    j = ' '.join(x.jump)
    for s in ('6 705 000', '14 400 000', '+7 695 000', '9 270 000', '+5 130 000', '3 000 000', '+11 400 000', '1 340 705', '1 757 613', '+416 908'):
        assert s in j, s
