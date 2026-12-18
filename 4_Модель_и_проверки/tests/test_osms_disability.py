"""В3-17 п. 9: ОСМС ст. 26 п. 1 пп. 12), ст. 28 п. 7 пп. 1), ст. 27 п. 3 пп. 1): лица с инвалидностью освобождены, работодатель за них не платит."""
from nk.total import worker, ip_general


def test_worker_inv3_exempt():
    a = worker(300_000, disability='inv3')['taxes']
    b = worker(300_000, disability='inv3', osms_exempt_disabled=False)['taxes']
    assert b['ВОСМС'] == 72_000 and b['ООСМС'] == 108_000 and round(b['СН']) == 190_080
    assert a['ВОСМС'] == 0 and a['ООСМС'] == 0 and round(a['СН']) == 194_400


def test_other_and_none_pay():
    for d in (None, 'other'):
        t = worker(300_000, disability=d)['taxes']
        assert t['ВОСМС'] == 72_000 and t['ООСМС'] == 108_000


def test_ip_general_inv12_no_vosms():
    a = ip_general(6_000_000, disability='inv12')['taxes']
    b = ip_general(6_000_000, disability='inv12', osms_exempt_disabled=False)['taxes']
    assert a['ВОСМС за себя'] == 0 and b['ВОСМС за себя'] > 0 and a['ИПН'] >= b['ИПН']
