"""Б3-112 п. 4: числа таблицы docs/v3/stupeni_bez_nahodki.md пересчитаны ядром."""
from nk.transport.tax import Vehicle, annual_tax
from nk.fees.sbory import axle_fee, dimension_fee


def t(kind, **k):
    return annual_tax(Vehicle(kind, **k))


def test_transport_steps():
    assert (t('moto', power_kw=55), t('moto', power_kw=56)) == (4325.0, 43250.0)
    assert [t('boat', power_hp=h) for h in (160, 161, 500, 501, 1000, 1001)] == [25950.0, 77850.0, 77850.0, 138400.0, 138400.0, 237875.0]
    assert [t('bus', seats=s) for s in (12, 13, 25, 26)] == [38925.0, 60550.0, 60550.0, 86500.0]
    assert [t('truck', payload_t=p) for p in (1, 1.01, 1.5, 1.51, 5, 5.01)] == [12975.0, 21625.0, 21625.0, 30275.0, 30275.0, 38925.0]


def test_axle_and_dimension_steps():
    a = [axle_fee(e, 100) for e in (10.0, 10.01, 20.0, 20.01, 30.0, 30.01)]
    assert [round(x, 1) for x in a] == [4757.5, 6055.0, 6055.0, 82175.0, 82175.0, 164350.0]
    assert round(82175 / 6055, 2) == 13.57 and round(6055 / 4757.5, 2) == 1.27 and 164350 / 82175 == 2.0
    assert round(82175 - 6055) == 76120
    assert [round(dimension_fee(h, 2.0, 0, 100), 1) for h in (4.5, 4.51)] == [3892.5, 7785.0]
    assert [round(dimension_fee(3.0, w, 0, 100), 1) for w in (3.0, 3.01)] == [3892.5, 8217.5]


def test_dop_b3112_pp5_10():
    """Б3-112 пп. 5-10: csv docs/v3/stupeni_bez_nahodki_dop.csv совпадает с пересчётом ядром (tools/stupeni_b3112.py)."""
    import csv
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
    import stupeni_b3112
    p = os.path.join(os.path.dirname(__file__), '..', 'docs', 'v3', 'stupeni_bez_nahodki_dop.csv')
    got = [tuple(r) for r in list(csv.reader(open(p, encoding='utf-8')))[1:]]
    want = [tuple(str(x) for x in r) for r in stupeni_b3112.rows()]
    assert got == want and len(got) == 18
    d = {r[2]: r for r in got}
    assert d['осевая нагрузка 40,0 -> 40,01 процента, 100 км, одна ось'][3:5] == ('164350.0', '216250.0')
    assert d['осевая нагрузка 50,0 -> 50,01 процента, 100 км, одна ось'][3:5] == ('216250.0', '432500.0')
    assert d['высота 5,0 -> 5,01 м, 100 км'][3:5] == ('7785.0', '15570.0')
    assert d['ширина 3,75 -> 3,76 м, 100 км'][3:5] == ('8217.5', '16435.0')
    assert d['легковой 1 100 -> 1 101 куб. см'][3:5] == ('4325.0', '8650.0')
    air = [r for r in got if r[1] == 'НК ст. 565 п. 5']
    assert [r[3:5] for r in air] == [('173000.0', '346000.0'), ('346000.0', '519000.0')]
