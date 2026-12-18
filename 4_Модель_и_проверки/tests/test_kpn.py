import pytest
from nk.kpn.core import *
A = pytest.approx


def test_rates():
    assert rate('other') == 0.20 and rate('agri') == 0.03 and rate('bank') == 0.25
    assert rate('social', 2026) == 0.05 and rate('social', 2027) == 0.10


def test_simple():
    # СГД 100 000 000, вычеты 70 000 000: 30 000 000 x 20% = 6 000 000
    r = kpn_year(100e6, 70e6, 0, LossBook())
    assert r.kpn == A(6e6) and r.taxable == A(30e6)


def test_agri():
    assert kpn_year(100e6, 70e6, 0, LossBook(), activity='agri').kpn == A(900000)


def test_loss_creation_and_use():
    b = LossBook()
    r = kpn_year(50e6, 80e6, 0, b, year=2026)          # убыток 30 000 000, налога 0
    assert r.kpn == 0 and b.losses[2026] == 30e6
    r = kpn_year(100e6, 70e6, 0, b, year=2027)         # 30 000 000 - 30 000 000 убытка = 0
    assert r.taxable == 0 and r.loss_used == A(30e6) and r.kpn == 0
    r = kpn_year(100e6, 70e6, 0, b, year=2028)         # убытки израсходованы
    assert r.kpn == A(6e6)


def test_loss_partial():
    b = LossBook(); b.add(2026, 10e6)
    r = kpn_year(100e6, 70e6, 0, b, year=2027)         # 30 - 10 = 20 000 000 x 20% = 4 000 000
    assert r.kpn == A(4e6) and b.losses[2026] == 0


def test_loss_expires():
    b = LossBook(); b.add(2026, 10e6)
    r = kpn_year(100e6, 70e6, 0, b, year=2037)         # 11-й год: уже нельзя (10 периодов: 2027-2036)
    assert r.kpn == A(6e6)
    b = LossBook(); b.add(2026, 10e6)
    assert kpn_year(100e6, 70e6, 0, b, year=2036).kpn == A(4e6)    # 10-й год включительно


def test_oldest_first():
    b = LossBook(); b.add(2026, 5e6); b.add(2027, 5e6)
    kpn_year(100e6, 70e6, 0, b, year=2028, )            # доход 30 000 000, оба убытка списаны
    assert b.losses[2026] == 0 and b.losses[2027] == 0


def test_credits_and_source():
    r = kpn_year(100e6, 70e6, 0, LossBook(), credits=1e6, withheld_at_source=500000)
    assert r.kpn == A(4.5e6)
    assert kpn_at_source(10e6) == A(1.5e6)


def test_reduction_337():
    assert kpn_year(100e6, 70e6, 10e6, LossBook()).kpn == A(4e6)


def test_g14_kpn_year_agri_coop_land():
    r = kpn_year(10_000_000, 0, 0, LossBook(), activity='agri_coop', coop_has_land=False)
    assert r.kpn == 2_000_000
    r = kpn_year(10_000_000, 0, 0, LossBook(), activity='agri_coop')
    assert r.kpn == 600_000
    r = kpn_year(10_000_000, 0, 0, LossBook(), activity='agri_coop', coop_has_land=False, coop_beekeeping=True)
    assert r.kpn == 600_000


def test_kpn_year_остатки_нулевые_при_положительном_налоге():
    """В3-96 п. 2 (kpn/core места 8, 9: значения по умолчанию carry и credit_unused в KpnResult). НК ст. 345 п. 4: при положительном КПН
    и без удержания у источника перенос (carry) и остаток зачёта (credit_unused) равны 0. Доход 100 000 000 минус вычеты 70 000 000
    дают КПН 6 000 000 (20%), остатки 0."""
    from nk.kpn.core import kpn_year, LossBook
    r = kpn_year(100e6, 70e6, 0, LossBook())
    assert r.kpn == pytest.approx(6_000_000)
    assert r.carry == 0
    assert r.credit_unused == 0
