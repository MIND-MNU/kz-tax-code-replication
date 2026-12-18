import pytest
from indep.entrepreneur import *
from indep.constants import *


def test_ep_shares_sum_to_one():
    assert sum(EP_SHARES.values()) == pytest.approx(1.0)


def test_ep_parts_match_social_rates():
    # доли ст. 822/244/249/251/27/28 дают ставки: ОПВ 10%, ОПВР 3,5%, СО 4,5%, ОСМС 2% и 3%
    p = single_payment(1_000_000)["parts"]
    assert p["opv"] == pytest.approx(0.248 * 0.403 * 1e6)
    assert p["opv"] / 1e6 == pytest.approx(0.10, abs=1e-3)
    assert p["opvr"] / 1e6 == pytest.approx(0.035, abs=1e-3)
    assert p["so"] / 1e6 == pytest.approx(0.045, abs=1e-3)
    assert p["osms_employee"] / 1e6 == pytest.approx(0.02, abs=1e-3)
    assert p["osms_employer"] / 1e6 == pytest.approx(0.03, abs=1e-3)


def test_ep_total_reading_a():
    assert single_payment(200000)["total"] == pytest.approx(49600)


def test_ep_capped_less_above_caps():
    big = 10_000_000
    assert single_payment_capped(big)["total"] < single_payment(big)["total"]
    assert single_payment_capped(300000)["total"] == pytest.approx(single_payment(300000)["total"])


def test_simplified_threshold():
    # 24 000 МРП = 103 800 000; доход по 20 млн в месяц, расходы на зарплату 3 млн в месяц
    inc = [20_000_000] * 6
    wage = [3_000_000] * 6
    r = simplified_year(inc, wage)
    # нарастающий итог 100 млн после 5 месяцев, 120 млн после 6-го > 103,8 млн: вычет только в 6-м месяце
    assert r["base"] == pytest.approx(120_000_000 - 3_000_000)
    assert r["tax"] == pytest.approx(0.04 * 117_000_000)


def test_simplified_limit_flag():
    assert simplified_year([600000 * MRP / 12 + 1] * 12, [0] * 12)["over_limit"]


def test_selfemployed():
    r = selfemployed_month(500000)
    assert r["ipn"] == 0 and r["opv"] == 5000 and r["so"] == 5000 and r["osms"] == 5000 and r["eligible"]
    assert not selfemployed_month(300 * MRP + 1)["eligible"]
    assert selfemployed_month(500000, platform_withheld=500000)["opv"] == 0
    # закон об ОСМС ст. 28 п. 5-2: доход для взноса не более 20 МЗП (1 700 000): с 2 000 000 взнос 17 000, не 20 000
    assert selfemployed_month(2_000_000)["osms"] == 17000 and selfemployed_month(1_700_000)["osms"] == 17000
    assert selfemployed_month(1_297_500)["osms"] == 12975


def test_kfh():
    assert kfh_special_year(10_000_000)["ipn"] == pytest.approx(50000)


def test_ip_oyr():
    # облагаемый доход 12 млн, без работников: взносы за себя помесячно от 1 млн
    r = ip_oyr_year(12_000_000, [0] * 12)
    assert r["opv"] == pytest.approx(12 * 0.1 * 1_000_000)
    assert r["so"] == pytest.approx(12 * 0.05 * 7 * 85000)
    assert r["osms"] == pytest.approx(12 * 0.05 * 1.4 * 85000)
    assert r["sn"] == pytest.approx(2 * 4325 * 12)
    assert ipn_ip_annual(230000 * MRP + 100) == pytest.approx(0.1 * 230000 * MRP + 15)


def test_ip_oyr_kfh_reduction():
    a = ip_oyr_year(30_000_000, [0] * 12)
    b = ip_oyr_year(30_000_000, [0] * 12, agri_kfh=True)
    assert b["ipn"] == pytest.approx(0.3 * a["ipn"])


def test_ip_oyr_ipn_no_so_deduction():
    # облагаемый доход 12 млн: вычеты ОПВ 1,2 млн, ОСМС 71 400, базовый 360 МРП = 1 557 000; СО в вычет не входит (ст. 402 пп. 3))
    r = ip_oyr_year(12_000_000, [0] * 12)
    base = 12_000_000 - 1_200_000 - 71_400 - 360 * 4325
    assert r["base"] == pytest.approx(base)
    assert r["ipn"] == pytest.approx(0.1 * base)


def test_ip_oyr_so_deductible_fork():
    """Р3.4-1 (В3-1): вариант Б вычитает СО за себя: 12 млн, СО 357 000, ИПН 917 160 -> 881 460."""
    a = ip_oyr_year(12_000_000, [0] * 12)
    b = ip_oyr_year(12_000_000, [0] * 12, so_deductible=True)
    assert a["ipn"] == pytest.approx(917_160) and b["ipn"] == pytest.approx(881_460)


def test_ip_oyr_social_deduction_disability():
    # НК ст. 411 п. 2, ст. 401 п. 1 пп. 3), ст. 404 п. 1: вычет 5000 МРП (пп. 1) или 882 МРП (пп. 2)) уменьшает базу ИПН
    a = ip_oyr_year(20_000_000, [0] * 12)
    b = ip_oyr_year(20_000_000, [0] * 12, social_deduction_mrp=5000)
    assert a["base"] - b["base"] == 5000 * MRP
    assert b["ipn"] < a["ipn"]


def test_ep_capped_opvr_floor_mzp_i2():
    """I2: Соцкодекс ст. 251 п. 2 ч. 2: доход для ОПВР не менее 1 МЗП и не более 50 МЗП; в чтении «все пределы» единого платежа
    доля ОПВР при доходе 10 000 тг считается от 85 000 (24,8% x 14,1% x 85 000 = 2 972,28)."""
    src = open("sources/social/st_0251.txt", encoding="utf8").read()
    assert "должен быть не менее минимального размера заработной платы и не должен превышать 50-кратный минимальный размер заработной платы" in src
    assert single_payment_capped(10_000)["parts"]["opvr"] == pytest.approx(EP_RATE * EP_SHARES["opvr"] * MZP)
    assert single_payment_capped(10_000)["parts"]["so"] == pytest.approx(EP_RATE * EP_SHARES["so"] * 10_000)   # у СО нижнего предела нет
    assert single_payment_capped(300_000)["parts"]["opvr"] == pytest.approx(EP_RATE * EP_SHARES["opvr"] * 300_000)
