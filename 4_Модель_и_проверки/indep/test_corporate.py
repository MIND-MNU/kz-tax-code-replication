import pytest
from indep.corporate import *
from indep.constants import *


def test_kpn():
    assert kpn(10_000_000) == 2_000_000
    assert kpn(10_000_000, "agri") == pytest.approx(300_000)
    assert kpn(-5, "bank") == 0
    assert kpn(1_000_000, "social", 2027) == pytest.approx(100_000)


def test_vat_threshold():
    assert not vat_registration_required(10000 * MRP)
    assert vat_registration_required(10000 * MRP + 1)


def test_vat_flow():
    ch = vat_charged(turnover_std=100_000_000, turnover_zero=50_000_000)
    assert ch == pytest.approx(16_000_000)
    # входной НДС 4 млн, оборот облагаемый 150, необлагаемый 50: зачёт 3 млн
    cr = vat_credit_proportional(4_000_000, 150_000_000, 200_000_000)
    assert cr == pytest.approx(3_000_000)
    assert vat_payable(ch, cr) == pytest.approx(13_000_000)
    assert vat_payable(1_000_000, 2_000_000) == -1_000_000
    assert vat_credit_proportional(500, 0, 0) == 500


def test_dividends():
    from indep.corporate import ipn_dividends
    assert ipn_dividends(1_000_000) == pytest.approx(50_000)
    thr = 230000 * MRP
    assert ipn_dividends(thr + 100) == pytest.approx(0.05 * thr + 15)


def test_loss_carryforward_i2():
    """I2: НК ст. 339 п. 1, ст. 393 п. 1: убыток прошлых периодов уменьшает налогооблагаемый доход, но не ниже нуля."""
    src = open("sources/nk/st_0339.txt", encoding="utf8").read()
    assert "переносится последовательно на последующие десять налоговых периодов включительно" in src
    assert taxable_after_loss(10_000_000, 3_000_000) == 7_000_000
    assert kpn(taxable_after_loss(10_000_000, 3_000_000)) == pytest.approx(1_400_000)   # 20% (ст. 357 п. 1) от 7 000 000
    assert taxable_after_loss(5_000_000, 8_000_000) == 0
    assert taxable_after_loss(-500, 1000) == 0 and taxable_after_loss(1000, 0) == 1000
