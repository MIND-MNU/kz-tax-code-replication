"""В3-26 п. 1: самозанятый с инвалидностью не платит ВОСМС (Закон об ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12))."""
import pytest
from nk import total


def test_self_employed_inv12_no_osms():
    base = total.self_employed(150_000)['taxes']
    for g in ('inv12', 'inv3'):
        r = total.self_employed(150_000, disability=g)['taxes']
        assert r['ВОСМС'] == 0.0 and r['ОПВ'] == base['ОПВ'] and r['СО'] == base['СО'] and r['ОПВР'] == base['ОПВР']
    assert total.self_employed(150_000, disability='other')['taxes']['ВОСМС'] == base['ВОСМС']   # 'other' инвалидностью не признан (osms_disability_exempt)
    assert base['ВОСМС'] > 0
    assert total.self_employed(150_000, disability='inv12', osms_exempt_disabled=False)['taxes']['ВОСМС'] == base['ВОСМС']


def test_person_burden_passes_disability():
    from types import SimpleNamespace
    from nk.run import person_burden
    a = person_burden(SimpleNamespace(status='self_employed', income_month=150_000, disability_group='inv12', property_gain=0, property_held_years=0, dividends_year=0))
    b = person_burden(SimpleNamespace(status='self_employed', income_month=150_000, disability_group=None, property_gain=0, property_held_years=0, dividends_year=0))
    assert a['tax:ВОСМС'] == 0.0 and b['tax:ВОСМС'] > 0
    assert b['total'] - a['total'] == pytest.approx(b['tax:ВОСМС'])
