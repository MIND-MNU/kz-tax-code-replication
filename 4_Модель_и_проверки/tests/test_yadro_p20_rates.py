"""Правки ядра по сплошной перепроверке, пачка p20: nk/kpn/rates.py (НК ст. 15, ст. 345 п. 2, ст. 357 п. 2, ст. 358)."""
from datetime import date

import pytest

from nk.kpn import rates as R


# --- social_org_kpn (НК ст. 15, ст. 330, ст. 357 п. 2) ---

def test_social_org_art15_p3_without_gross():
    # НК ст. 15 п. 1, 3: доля считается с доходами п. 3; СГД не задан, затрат нет (СГД = налогооблагаемый доход 20 млн):
    # (17 + 1) / 20 = 90 %: социальная организация, вариант А: 17 000 000 x 5 % + 3 000 000 x 20 % = 1 450 000
    f = R.social_org_kpn
    assert f(20_000_000, 17_000_000, 2026, 'A', None, None, 1_000_000, 0.0) == pytest.approx(1_450_000)
    assert f(20_000_000, 17_000_000, 2026, 'A', None, None, 0.0, 0.0) == pytest.approx(4_000_000)    # 85 %: 20 000 000 x 20 %


def test_social_org_with_gross_kept():
    # совпало: СГД 100 млн, соцдоход 90 млн: 10 000 000 x 5 % + 10 000 000 x 20 % = 2 500 000
    assert R.social_org_kpn(20_000_000, 10_000_000, 2026, 'A', 100_000_000, 90_000_000, 0.0, 0.0) == pytest.approx(2_500_000)


def test_social_org_nonprofit_330():
    # НК ст. 357 п. 2 пп. 3) «кроме применяющих статью 330»; ст. 330: НКО социальной сферы уменьшает КПН на 100 %: к уплате 0
    f = R.social_org_kpn
    assert f(20_000_000, 18_000_000, 2026, 'A', None, None, 0.0, 0.0) == pytest.approx(1_300_000)     # 900 000 + 400 000
    assert f(20_000_000, 18_000_000, 2026, 'A', None, None, 0.0, 0.0, nonprofit_330=True) == 0


def test_social_org_other_activity_rate():
    # НК ст. 357 п. 2 пп. 1), 2), 4): несоциальная часть 2 000 000 по ставке своего вида деятельности
    f = R.social_org_kpn
    assert f(20_000_000, 18_000_000, 2026, 'A', None, None, 0.0, 0.0, other_activity='agri') == pytest.approx(900_000 + 60_000)
    assert f(20_000_000, 18_000_000, 2026, 'A', None, None, 0.0, 0.0, other_activity='agri_coop') == pytest.approx(900_000 + 120_000)
    assert f(20_000_000, 18_000_000, 2026, 'A', None, None, 0.0, 0.0, other_activity='casino') == pytest.approx(900_000 + 500_000)
    with pytest.raises(ValueError):
        f(20_000_000, 18_000_000, other_activity='social')
    with pytest.raises(ValueError):
        f(20_000_000, 18_000_000, other_activity='agro')


# --- tax_period (НК ст. 358) ---

def test_tax_period_created_after_year():
    # НК ст. 358 п. 2: создано 15.03.2027: в 2026 году периода нет
    assert R.tax_period(date(2026, 3, 15), None, 0, 2026) == (date(2026, 3, 15), date(2026, 12, 31), 0)
    with pytest.raises(ValueError):
        R.tax_period(date(2027, 3, 15), None, 0, 2026)


def test_tax_period_liquidated_before_year():
    # НК ст. 358 п. 3: ликвидировано 30.06.2025: в 2026 году периода нет
    assert R.tax_period(None, date(2026, 12, 30), 0, 2026) == (date(2026, 1, 1), date(2026, 12, 30), 0)
    with pytest.raises(ValueError):
        R.tax_period(None, date(2025, 6, 30), 0, 2026)


def test_tax_period_reorg_not_terminated():
    # НК ст. 358 п. 3: «реорганизовано»: при присоединении или выделении лицо, к которому присоединяют (из которого выделяют), не прекращается
    assert R.tax_period(None, date(2026, 6, 30), 0, 2026) == (date(2026, 1, 1), date(2026, 6, 30), 0)
    assert R.tax_period(None, date(2026, 6, 30), 0, 2026, terminated=False) == (date(2026, 1, 1), date(2026, 12, 31), 0)


def test_tax_period_simplified_months():
    # НК ст. 358 п. 5: исключить больше, чем длится период (01.07-31.12.2026: 6 месяцев), нельзя; «исключительно»
    assert R.tax_period(None, None, 12, 2026) == (date(2026, 1, 1), date(2026, 12, 31), 12)
    assert R.tax_period(date(2026, 7, 1), None, 6, 2026) == (date(2026, 7, 1), date(2026, 12, 31), 6)
    with pytest.raises(ValueError):
        R.tax_period(date(2026, 7, 1), None, 9, 2026)
    assert R.tax_period(None, None, 6, 2026, simplified_exclusive=False) == (date(2026, 1, 1), date(2026, 12, 31), 0)


# --- kpn_by_activity (НК ст. 357 п. 2, ст. 16 п. 2, ст. 345 п. 2) ---

def test_by_activity_agri_own_production():
    # пп. 1): переработка продукции собственного производства; покупное сырьё: пп. 5) 20 %
    assert R.kpn_by_activity(1_000_000, 'agri', 2026) == pytest.approx(30_000)
    assert R.kpn_by_activity(1_000_000, 'agri', 2026, own_production=False) == pytest.approx(200_000)


def test_by_activity_coop_pp1_income():
    # пп. 2) «кроме соответствующих подпункту 1)»: доход кооператива по пп. 1): 3 %
    assert R.kpn_by_activity(1_000_000, 'agri_coop', 2026, True, False) == pytest.approx(60_000)
    assert R.kpn_by_activity(1_000_000, 'agri_coop', 2026, True, False, coop_pp1_income=True) == pytest.approx(30_000)


def test_by_activity_coop_beekeeping_r39_6():
    # Р3.9-6: кооператив без земли только перерабатывает и продаёт собственный мёд: Б 6 % = 60 000, А 20 % = 200 000
    f = R.kpn_by_activity
    # было: умолчание 'B' (60 000 без параметра), у kpn_year умолчание 'A'; по решению владельца обе функции берут умолчание из nk.kpn.core.COOP_READING;
    # было 'A' (I8: 200 000 без параметра), стало 'B' (решение владельца 10.12.2026, задание I9: общим вариант Б): 60 000
    assert f(1_000_000, 'agri_coop', 2026, False, True, coop_bee_production=False, reading_r39_6='B') == pytest.approx(60_000)
    assert f(1_000_000, 'agri_coop', 2026, False, True, coop_bee_production=False) == pytest.approx(60_000)
    assert f(1_000_000, 'agri_coop', 2026, False, True, coop_bee_production=False, reading_r39_6='A') == pytest.approx(200_000)
    assert f(1_000_000, 'agri_coop', 2026, False, True, reading_r39_6='A') == pytest.approx(60_000)
    with pytest.raises(ValueError):
        f(1_000_000, 'agri_coop', reading_r39_6='C')


def test_by_activity_social_before_code():
    # НК ст. 848 п. 1: кодекс вводится с 01.01.2026; ставки пп. 3) за 2025 год нет
    assert R.kpn_by_activity(1_000_000, 'social', 2026) == pytest.approx(50_000)
    with pytest.raises(ValueError):
        R.kpn_by_activity(1_000_000, 'social', 2025)


def test_by_activity_social_nonprofit_330():
    # пп. 3) «кроме применяющих статью 330»: исчисленный по пп. 5) 1 000 000 x 20 % = 200 000 (уменьшение на 100 % по ст. 330 отдельно)
    assert R.kpn_by_activity(1_000_000, 'social', 2026, nonprofit_330=True) == pytest.approx(200_000)


def test_by_activity_social_org_r32_11():
    # Р3.2-11 через social_org_kpn: доход 60 000 000, из них 54 000 000 социальных: А 2 700 000 + 1 200 000 = 3 900 000; Б 3 000 000
    f = R.kpn_by_activity
    assert f(60_000_000, 'social', 2026) == pytest.approx(3_000_000)
    assert f(60_000_000, 'social', 2026, social_org=dict(social_part=54_000_000, reading='A')) == pytest.approx(3_900_000)
    assert f(60_000_000, 'social', 2026, social_org=dict(social_part=54_000_000, reading='B')) == pytest.approx(3_000_000)
    # ст. 15 п. 1: 89 % СГД: не социальная организация, 20 %; ст. 15 п. 4: подакцизные товары
    assert f(1_000_000, 'social', 2026, social_org=dict(social_part=890_000)) == pytest.approx(200_000)
    assert f(1_000_000, 'social', 2026, social_org=dict(social_part=1_000_000, excise_income=1)) == pytest.approx(200_000)


def test_by_activity_bank():
    # пп. 4): кредитование субъектов предпринимательства по пп. 5) 20 %; не банк второго уровня: 20 %
    f = R.kpn_by_activity
    assert f(1_000_000, 'bank', 2026) == pytest.approx(250_000)
    assert f(1_000_000, 'bank', 2026, sme_lending_part=1_000_000) == pytest.approx(200_000)
    assert f(1_000_000, 'bank', 2026, second_tier_bank=False) == pytest.approx(200_000)


def test_by_activity_base_345_p2():
    # НК ст. 345 п. 2: база = налогооблагаемый доход - уменьшение по ст. 337 - переносимые убытки
    f = R.kpn_by_activity
    assert f(1_000_000, 'other', 2026) == pytest.approx(200_000)
    assert f(1_000_000, 'other', 2026, reduction_337=250_000) == pytest.approx(150_000)     # 750 000 x 20 %
    assert f(1_000_000, 'other', 2026, losses_carried=500_000) == pytest.approx(100_000)    # 500 000 x 20 %


def test_r39_6_odno_umolchanie():
    # Р3.9-6: kpn_by_activity и kpn_year берут умолчание из одной константы nk.kpn.core.COOP_READING; цена разницы 14 п. п.:
    # 140 000 тенге на 1 000 000 тенге налогооблагаемого дохода (ст. 357 п. 2 пп. 5) 20 % против пп. 2) 6 %)
    import inspect
    from nk.kpn import core as C
    from nk.kpn.core import LossBook, kpn_year
    assert inspect.signature(R.kpn_by_activity).parameters['reading_r39_6'].default == C.COOP_READING
    # было 'A' (I8), стало 'B' (решение владельца 10.12.2026, задание I9: общим вариант Б)
    assert inspect.signature(kpn_year).parameters['coop_reading'].default == C.COOP_READING == 'B'
    a = R.kpn_by_activity(1_000_000, 'agri_coop', 2026, False, True, coop_bee_production=False, reading_r39_6='A')
    b = R.kpn_by_activity(1_000_000, 'agri_coop', 2026, False, True, coop_bee_production=False)
    assert a - b == pytest.approx(140_000)
    ya = kpn_year(1_000_000, 0.0, 0.0, LossBook(), 2026, 'agri_coop', 0.0, 0.0, False, False, coop_bee_processing_only=True, coop_reading='A').kpn
    yb = kpn_year(1_000_000, 0.0, 0.0, LossBook(), 2026, 'agri_coop', 0.0, 0.0, False, False, coop_bee_processing_only=True).kpn
    assert (ya, yb) == (pytest.approx(a), pytest.approx(b))
