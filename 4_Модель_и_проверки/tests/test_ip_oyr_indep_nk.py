"""В3-11: ИПН ИП на ОУР с социальным вычетом (НК ст. 411 п. 2, ст. 401 п. 1 пп. 3), ст. 404 п. 1): nk против indep и ручной расчёт."""
import pytest
from nk import total
from indep import entrepreneur as ie

# ручной расчёт: прибыль 40 000 000, ОПВ 4 000 000 (10% с 3 333 333 в месяц), ОСМС 71 400, базовый вычет 1 557 000 (360 МРП)
CASES = [(None, 0.0, 3_437_160), ('inv12', 5000.0, 1_274_660), ('inv3', 882.0, 3_055_695)]


@pytest.mark.parametrize('disab,mrp,expected', CASES)
def test_ip_oyr_social_deduction_disability(disab, mrp, expected):
    kw = {} if disab is None else {'disability': disab}
    assert round(total.ip_general(40_000_000, **kw, osms_exempt_disabled=False)['taxes']['ИПН']) == expected
    assert round(ie.ip_oyr_year(40_000_000, [0] * 12, social_deduction_mrp=mrp)['ipn']) == expected
