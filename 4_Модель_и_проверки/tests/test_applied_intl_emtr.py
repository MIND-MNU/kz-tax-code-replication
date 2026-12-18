import csv
import os

from nk.applied.intl import emtr as E
from nk.applied.intl import run_emtr

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'v4', 'intl', 'emtr')


def test_slovakia_reproduced_eight_assets():
    # Hanappi 2018, табл. 2-4, Словакия 2015, собственный капитал: A, EATR, EMTR воспроизведены до 0,1 пункта по 8 из 9 активов
    rows = run_emtr.validation_rows()
    bad = {r[2] for r in rows if abs(r[6]) > 0.05}
    assert bad == {'RD'}
    assert len([r for r in rows if r[2] != 'RD']) == 24


def test_inventory_emtr_equals_statutory_rate():
    m = E.Macro(**E.SCEN[1])
    assert round(E.emtr(0.20, 0.0, 0.0, m)[0], 6) == 0.20


def test_kz_numbers_base_scenario1():
    m = E.Macro(**E.SCEN[1])
    res = E.run(0.20, 'base', m, 'equity')
    assert round(res['MAP'][0] * 100, 1) == 14.5      # группа I, 10%
    assert round(res['MAE'][0] * 100, 1) == 14.6      # группа II, 25%
    assert round(res['PC'][0] * 100, 1) == 25.4       # группа III, 40%
    assert round(res['RD'][0] * 100, 1) == 25.8       # группа IV, 15%


def test_preferences_cut_buildings_not_rd():
    m = E.Macro(**E.SCEN[1])
    base = E.run(0.20, 'base', m, 'equity')
    pref = E.run(0.20, 'pref', m, 'equity')
    assert round(pref['MAP'][0] * 100, 1) == 2.6
    assert pref['RD'] == base['RD']      # НК ст. 283 п. 3: приобретённые НИОКР в перечне объектов нет
    assert pref['MAP'][0] < base['MAP'][0]


def test_debt_below_equity_and_csv_written():
    m = E.Macro(**E.SCEN[1])
    eq, de = E.run(0.20, 'pref', m, 'equity'), E.run(0.20, 'pref', m, 'debt')
    assert all(de[a][0] < eq[a][0] for a in eq)
    assert os.path.exists(os.path.join(OUT, 'kz_emtr.csv'))
    rows = list(csv.DictReader(open(os.path.join(OUT, 'kz_emtr.csv'), encoding='utf-8')))
    assert len(rows) == 2 * 5 * 2 * 11


def test_ip_rights_art269_and_art337():
    # В4-13: НК ст. 269 п. 2 (A = tau/(1+rho)) и ст. 337 п. 1 пп. 6) (A = 3 tau/(1+rho))
    m = E.Macro(**E.SCEN[1])
    em, ea, pt = E.run_ip(0.20, 'ip269', m, 'equity')
    assert round(em * 100, 1) == 6.7 and round(ea * 100, 1) == 16.4
    em, ea, pt = E.run_ip(0.20, 'ip337', m, 'equity')
    assert em is None and round(pt * 100, 2) == -4.77 and round(ea * 100, 1) == -24.1
    assert E.run(0.20, 'base', m, 'equity')['SW'][0] > E.run(0.20, 'pref', m, 'equity')['SW'][0]
    assert round(E.run(0.20, 'base', m, 'equity')['SW'][0] * 100, 1) == 31.1
    assert round(E.run(0.20, 'pref', m, 'equity')['SW'][0] * 100, 1) == 16.6
