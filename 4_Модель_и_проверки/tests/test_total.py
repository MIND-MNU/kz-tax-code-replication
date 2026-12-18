"""Сквозные примеры (10). МЗП 85 000, МРП 4325. Суммы посчитаны вручную, см. комментарии."""
import pytest
from nk.total import worker, self_employed, ip_simplified, ip_general, too_general
A = pytest.approx


def test_1_worker_300k():
    # ИПН 12 x 13 425 = 161 100; ОПВ 360 000; ВОСМС 72 000; ОПВР 126 000; СО 162 000; ООСМС 108 000; СН 190 080
    r = worker(300000)
    assert r['taxes']['ИПН'] == A(161100) and r['taxes']['СН'] == A(190080)
    assert r['total'] == A(1179180) and r['rate'] == A(1179180 / 3600000)


def test_2_worker_min_wage():
    # 85 000: ИПН 0; ОПВ 102 000; ВОСМС 20 400; ОПВР 35 700; СО 51 000; ООСМС 30 600; СН 53 856 -> 293 556
    assert worker(85000)['total'] == A(293556)


def test_3_worker_net():
    assert worker(300000)['net_to_person'] == A(3006900)       # 12 x 250 575


def test_4_self_employed():
    assert self_employed(500000)["total"] == A(240000)         # ОПВ, ОПВР, ОСМС по 1% x 6 000 000 = 60 000 каждый; СО 1% x 500 000 x 12 = 60 000


def test_5_self_employed_ineligible():
    with pytest.raises(ValueError):
        self_employed(1300000)


def test_6_ip_simplified():
    # ИПН 4% x 60 000 000 = 2 400 000; ОПВ 5 100 000; СО 357 000; ОСМС 71 400 -> 7 928 400
    r = ip_simplified([5e6] * 12)
    assert r['total'] == A(7928400)


def test_7_ip_general():
    # облагаемый: 60 000 000 - ОПВ 5 100 000 - ОСМС 71 400 - базовый вычет 1 557 000 = 53 271 600, ИПН 10% = 5 327 160
    # + ОПВ 5 100 000 + СО 357 000 + ОСМС 71 400 + СН 103 800 = 10 959 360
    assert ip_general(60e6)['taxes']['ИПН'] == A(5327160)
    assert ip_general(60e6)['total'] == A(10959360)


def test_8_ip_general_employees():
    assert ip_general(60e6, employees=3)['taxes']['СН'] == A(259500)   # 5 x 4325 x 12


def test_9_too():
    r = too_general(100e6, 70e6)
    assert r['total'] == A(7200000) and r['rate'] == A(0.24)   # КПН 6 000 000 + ИПН 5% x 24 000 000


def test_10_too_loss_and_no_dividends():
    assert too_general(50e6, 80e6)['total'] == 0
    assert too_general(100e6, 70e6, distribute_dividends=False)['total'] == A(6000000)
