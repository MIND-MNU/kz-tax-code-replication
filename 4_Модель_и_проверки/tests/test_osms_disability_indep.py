"""В3-17 п. 9 в indep: закон об ОСМС ст. 26 п. 1 пп. 12), ст. 27 п. 3 пп. 1), ст. 28 п. 7 пп. 1): лицо с инвалидностью освобождено от взносов, работодатель от отчислений. nk против indep."""
import pytest
from nk import total
from indep.employee import employee_year
from indep import entrepreneur as ie


@pytest.mark.parametrize('dis,ded', [('inv12', 5000.0), ('inv3', 882.0)])
def test_worker_exempt_nk_indep(dis, ded):
    t = employee_year([300_000] * 12, social_deduction_mrp=ded, osms_exempt=True)
    n = total.worker(300_000, disability=dis)['taxes']
    assert t['osms_employee'] == 0 and t['osms_employer'] == 0
    for a, b in (('ipn', 'ИПН'), ('opv', 'ОПВ'), ('opvr', 'ОПВР'), ('so', 'СО'), ('sn', 'СН'), ('osms_employee', 'ВОСМС'), ('osms_employer', 'ООСМС')):
        assert t[a] == pytest.approx(n[b], abs=1.0), (dis, b)


def test_worker_pays_without_exemption():
    t = employee_year([300_000] * 12)
    assert t['osms_employee'] == pytest.approx(72_000) and t["osms_employer"] == pytest.approx(108_000)


@pytest.mark.parametrize('dis,ded', [('inv12', 5000.0), ('inv3', 882.0)])
def test_ip_oyr_exempt_nk_indep(dis, ded):
    n = total.ip_general(40_000_000, disability=dis)['taxes']
    a = ie.ip_oyr_year(40_000_000, [0] * 12, social_deduction_mrp=ded, osms_exempt=True)
    assert n['ВОСМС за себя'] == 0 and a['osms'] == 0
    assert a['ipn'] == pytest.approx(n['ИПН'], abs=1.0)
