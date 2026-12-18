"""Д3-5: административные обязанности домохозяйств и событийные обязанности бизнеса."""
import pandas as pd
from nk.analysis import admin_hh as A


def test_household_counts_match_audit():
    d = A.run()
    o = d[d.population == 'исходная']
    assert len(o) == 2000 and len(d) == 3200
    assert int(o.property.sum()) == 1703 and int(o.transport.sum()) == 866      # Д3-15: только при налоге больше 0 (было 1832 и 885: льготники ст. 597 п. 2, ст. 563 п. 3 пп. 6) без обязанности); деклараций 97 (63 цифровых активов по != 0), Д3-13
    assert int(o.declarations.sum()) == 97


def test_hh_row_declaration_triggers():
    g = pd.DataFrame([dict(dwelling_value=0, land_area_ha=0, second_property_value=0, cars_count=0, property_gain=0.0, property_held_years=0.0,
                           dividends_year=0.0, foreign_account_amount=4_325_001.0, digital_gain_year=0.0)])
    assert A.hh_row(g)['declarations'] == 1
    g.loc[0, 'foreign_account_amount'] = 4_325_000.0                              # порог не включён (ст. 417 п. 1 пп. 4): более 1000 МРП
    assert A.hh_row(g)['declarations'] == 0
    g.loc[0, 'cars_count'] = 1
    r = A.hh_row(g)
    assert r['transport'] == 1 and r['payments'] == 1 and r['hours'] == A.H_TRANSPORT_CALC + A.H_PAYMENT


def test_disproportionate_household():
    d = A.run().set_index('hh_id')
    assert round(d.loc[479, 'tax_direct']) == 50 and round(d.loc[479, 'cost_to_tax_high'], 1) == 22.8
    assert round(d.loc[353, 'cost_to_tax_high'], 1) == 30.4


def test_events_table():
    assert len(A.EVENTS) == 13 and all(len(e) == 5 for e in A.EVENTS)


def test_events_d3_16():
    """Д3-16: п. 12 ст. 716 (перевод органом, даты), изменение карточки ККМ, дополнение «не вошло» (порог ст. 144 п. 2 пп. 3))."""
    ev = {e[1]: e for e in A.EVENTS}
    sp = next(e for e in A.EVENTS if 'ст. 716 п. 11, 12' in e[1])
    assert 'не называет' not in sp[3] and 'п. 12 ч. 2' in sp[3] and 'п. 12 ч. 3-4' in sp[3]
    kkm = next(e for e in A.EVENTS if 'ст. 111' in e[1])
    assert 'ст. 111 п. 2 пп. 4)' in kkm[2]
    assert 2_000_000 * 4325 == 8_650_000_000
    txt = open('reports/v3/admin.md', encoding='utf-8').read()
    for k in ('ст. 145 п. 1 ч. 2', 'ст. 147 п. 1', 'ст. 139 п. 1', 'ст. 82 п. 1 пп. 7)', 'ст. 133', 'ст. 117', 'ст. 108', 'ст. 109'):
        assert k in txt, k


def test_exempt_without_duty():
    """Д3-15: у льготника налог 0, обязанности по имуществу или транспорту нет (ст. 597 п. 2, ст. 563 п. 3 пп. 6))."""
    g = pd.DataFrame([dict(dwelling_value=1.0, land_area_ha=0, second_property_value=0, cars_count=1, property_gain=0.0, property_held_years=0.0,
                           dividends_year=0.0, foreign_account_amount=0.0, digital_gain_year=0.0)])
    r = A.hh_row(g, prop_tax=0.0, trans_tax=0.0)
    assert r['property'] == 0 and r['transport'] == 0 and r['payments'] == 0
    r = A.hh_row(g, prop_tax=100.0, trans_tax=0.0)
    assert r['property'] == 1 and r['transport'] == 0
