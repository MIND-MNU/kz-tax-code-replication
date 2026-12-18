"""В3-105 п. 1: тесты нормы для nk/regimes/uproshch2017.py (раньше тестов, читающих модуль напрямую, не было).
НК 2017 (ред. 2019) ст. 687 п. 1 (3%), п. 2 (уменьшение на 1,5% за работника), ст. 688 п. 2 (1/2 налога); sources/nk2017."""
from nk.regimes.uproshch2017 import uproshch_2017 as f


def test_stavka_3_procenta():
    r = f(55_000_000, 0, False)
    assert r["910.00.005"] == 1_650_000
    assert r["910.00.006"] == 0
    assert r["910.00.007"] == 1_650_000
    assert r["910.00.008"] == 825_000


def test_umenshenie_15_procenta_za_rabotnika():
    r = f(55_000_000, 24, True)
    assert r["910.00.006"] == 594_000
    assert r["910.00.007"] == 1_056_000
    assert r["910.00.008"] == 528_000


def test_odin_rabotnik():
    r = f(1_000_000, 1, True)
    assert (r["910.00.005"], r["910.00.006"], r["910.00.007"], r["910.00.008"]) == (30_000, 450, 29_550, 14_775)


def test_uslovie_zp_ne_vypolneno_umenshenia_net():
    r = f(1_000_000, 10, False)
    assert r["910.00.006"] == 0 and r["910.00.007"] == 30_000


def test_okruglenie_vniz_celye_tenge():
    r = f(1_000, 3, True)
    assert r["910.00.005"] == 30 and r["910.00.006"] == 1 and r["910.00.007"] == 29 and r["910.00.008"] == 14
