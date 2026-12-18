"""12.1.3: узлы за рубежом, аренда против покупки и строительства."""
from dataclasses import replace
import pytest
from nk.applied.zerno.zagranica import NODES, npv, payback_years, breakeven_flow


def test_lease_has_no_capital_and_positive_npv():
    assert all(npv(n, 'lease') > 0 for n in NODES)


def test_ownership_needs_guaranteed_flow():
    h = [n for n in NODES if n.country == 'Афганистан'][0]
    be = breakeven_flow(h, 'buy')
    assert be is not None and 1.3e6 < be < 1.5e6                       # покупка выигрывает у аренды только при потоке выше ~1,39 млн т
    assert npv(h, 'buy', be + 1e5) > npv(h, 'lease', be + 1e5) and npv(h, 'buy', be - 1e5) < npv(h, 'lease', be - 1e5)
    assert breakeven_flow(h, 'build') is None


def test_dearer_lease_lowers_breakeven():
    n = NODES[0]
    assert breakeven_flow(n, 'buy') is None
    assert breakeven_flow(replace(n, lease_usd_t=n.lease_usd_t * 1.5), 'buy') < n.capacity_t


def test_payback_and_bad_option():
    n = NODES[1]
    assert payback_years(n, 'build') == pytest.approx(30e6 / ((8 - 3) * 800e3) + 2)
    with pytest.raises(ValueError):
        npv(n, 'rent')
