"""Тесты indep.employee: числа посчитаны вручную по тексту норм."""
import pytest
from indep.employee import *
from indep.constants import *


def test_salary_500k_month():
    t = employee_year([500000])
    assert t["opv"] == 50000
    assert t["osms_employee"] == 10000
    assert t["osms_employer"] == 15000
    assert t["opvr"] == 0.035 * 500000
    assert t["so"] == 0.05 * 450000
    # ИПН: 500000-50000-10000-129750 = 310250, 10%
    assert t["ipn"] == pytest.approx(31025)
    # СН: (500000-50000-10000)*6%
    assert t["sn"] == pytest.approx(26400)


def test_mzp_salary_min_bases():
    t = employee_year([85000])
    # база 76500 меньше МЗП: СО считается от МЗП (Соцкодекс ст. 245 п. 1)
    assert t["so"] == pytest.approx(0.05 * 85000)
    # СН: база 85000-8500-1700=74800 больше 14 МРП=60550
    assert t["sn"] == pytest.approx(0.06 * 74800)
    # ИПН: 74800-129750<0 -> 0
    assert t["ipn"] == 0


def test_sn_floor_14_mrp():
    # доход 70000: база 70000-7000-1400=61600 > 60550; доход 65000: 65000-6500-1300=57200 < 60550 -> 60550
    assert sn_month(65000, 6500, 1300) == pytest.approx(0.06 * 14 * MRP)
    assert sn_month(65000, 6500, 1300, hire_or_fire_month=True) == pytest.approx(0.06 * 57200)


def test_caps():
    big = 10_000_000
    assert opv_employee(big) == pytest.approx(0.1 * 50 * MZP)
    assert osms_employee(big) == pytest.approx(0.02 * 20 * MZP)
    assert osms_employer(big) == pytest.approx(0.03 * 40 * MZP)
    assert opvr(big) == pytest.approx(0.035 * 50 * MZP)
    assert so_employee(big, opv_employee(big)) == pytest.approx(0.05 * 7 * MZP)


def test_ipn_progressive_year():
    thr = 8500 * MRP
    assert ipn_annual(thr) == pytest.approx(0.1 * thr)
    assert ipn_annual(thr + 1000) == pytest.approx(0.1 * thr + 150)


def test_cumulative_matches_annual():
    # 12 месяцев по 5 млн: годовая база над порогом, итог = ipn_annual от суммы баз
    t = employee_year([5_000_000] * 12)
    opv = 0.1 * 50 * MZP
    osms = 0.02 * 20 * MZP
    base = 12 * (5_000_000 - opv - osms - 30 * MRP)
    assert t["ipn"] == pytest.approx(ipn_annual(base))


def test_basic_deduction_year_cap():
    # вычет 30 МРП за месяц, всего не более 360 МРП: 12 месяцев ровно 360
    t = employee_year([300000] * 12)
    base = 12 * (300000 - 30000 - 6000 - 30 * MRP)
    assert t["ipn"] == pytest.approx(0.1 * base)


def test_gph():
    r = gph_payment(300000)
    assert r["opv"] == 30000
    assert r["osms"] == 6000
    assert r["so"] == pytest.approx(0.05 * 270000)
    assert r["ipn"] == pytest.approx(0.1 * (300000 - 30000 - 6000 - 13500 - 129750))


def test_osms_exempt_disabled_i2():
    """I2: закон об ОСМС ст. 28 п. 7 пп. 1) (взносы работника), ст. 27 п. 3 пп. 1) (отчисления работодателя), ст. 26 п. 1 пп. 12)
    «лица с инвалидностью»: оклад 500 000 за месяц, ВОСМС и ООСМС 0, вычет ОСМС из базы ИПН и объекта СН тоже 0."""
    src = open("sources/osms_rus.txt", encoding="utf8").read()
    assert "12) лица с инвалидностью;" in src and "7. Освобождаются от уплаты взносов в фонд:" in src
    assert "1) лиц, указанных в подпунктах 1), 5), 7), 11), 12) и 13) пункта 1 статьи 26 настоящего Закона;" in src
    t = employee_year([500000], osms_exempt=True)
    assert t["osms_employee"] == 0 and t["osms_employer"] == 0
    assert t["ipn"] == pytest.approx(0.10 * (500000 - 50000 - 129750))   # 32 025
    assert t["sn"] == pytest.approx(0.06 * (500000 - 50000))             # 27 000
