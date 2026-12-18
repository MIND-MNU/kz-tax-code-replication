"""В3-34 п. 3: закрыты выжившие мутанты nk/regimes/core.py (18 из 154; строка 90 `after >= 0` -> `> 0` эквивалентна: -0.0 == 0.0)."""
import pytest
from nk.regimes import core as c
from nk.regimes.rules import simplified_conditions
from nk.ipn.params import Params

MRP = Params().mrp
LIM = 600000 * MRP


def test_unified_rates_by_year_art822_p1_p2():
    for y, rate in ((2026, 0.248), (2027, 0.258), (2028, 0.263), (2030, 0.263)):
        r = c.unified_payment(1_000_000.0, y, variant='A')    # было: умолчание 'A' (I11a: умолчание Р-11 'B', потолки СО 7 МЗП и др.)
        assert r['total'] == pytest.approx(rate * 1_000_000) and r['rate'] == pytest.approx(rate)
    assert c.UNIFIED_RATE == {2026: 0.248, 2027: 0.258, 2028: 0.263}
    assert c.UNIFIED_IPN_SHARE == {2026: 0.073, 2027: 0.070, 2028: 0.069}
    for y in (2026, 2027, 2028):
        assert c.UNIFIED_IPN_SHARE[y] == c.UNIFIED_SHARES[y]['ipn']
        assert sum(c.UNIFIED_SHARES[y].values()) == pytest.approx(1.0)


def test_unified_zero_gross_rate_art822():
    assert c.unified_payment(0.0, 2026)['rate'] == pytest.approx(0.248)
    assert c.unified_payment(0.0, 2026, exempt=('opv',))['rate'] == pytest.approx(0.248 * (1 - 0.403))


def test_farm_other_activity_conditions_art715_p2():
    assert c.farm_other_activity_tax(1_000.0, LIM + 1)['eligible'] is False      # доход прочей деятельности выше предела: КФХ доход вычитается один раз, не дважды
    r = c.farm_other_activity_tax(50_000_000.0, 10_000_000.0)
    assert r['total'] == 650_000.0 and r['eligible'] is True
    z = c.farm_other_activity_tax(0.0, 0.0)
    assert z['other_tax'] == 0.0 and z['total'] == 0.0
    bad = c.farm_other_activity_tax(1_000.0, LIM + 1)
    assert bad['other_tax'] is None and bad['total'] == 5.0                       # 0,5% от 1 000, прочий налог не считается


def test_self_employed_ineligible_has_zero_ipn_art718():
    r = c.self_employed_month(300 * MRP + 1)
    assert r == {'eligible': False, 'ipn': 0.0, 'total': None}


def test_farm_income_defaults_and_carryback_art729():
    assert c.farm_income() == 0.0 and c.farm_income(agri_sales=1000.0) == 1000.0
    assert c.farm_income(agri_sales=1000.0, excise_part=300.0) == 700.0
    assert c.farm_adjustment_carryback(0.5, 0.0) == (0.5, 0.0) and c.farm_adjustment_carryback(0.0, 0.0) == (0.0, 0.0)
    assert c.farm_adjustment_carryback(0.0, -2_000_000.0) == (0.0, 2_000_000.0)


def test_social_support_zero_and_limit_art9():
    assert c.social_support_split(0.0) == (0.0, 0.0) and c.social_support_split(-5.0) == (0.0, 0.0)
    assert c.social_support_split(647 * MRP + 1.0) == (647 * MRP, 1.0)


def test_simplified_year_only_twelve_months_art727():
    r = c.simplified_year([1_000_000.0] * 13, [0.0] * 13)
    assert r['tax'] == pytest.approx(12 * 1_000_000 * 0.04)
