"""Правки ядра p40: nk/subsoil/ndpi_min.py (НК ст. 74, 781, 782, 785, 787, 788, ст. 64 п. 2)."""
from datetime import date

import pytest

from nk.subsoil import ndpi_min as N


# --- payment_due (НК ст. 788, ст. 787, ст. 64 п. 2 ч. 2) ---

def test_payment_due_transfer_offbalance():
    # ст. 788 ч. 2: 25 число месяца, следующего за кварталом; I кв. 2027: 25.04.2027 воскресенье -> 26.04.2027 (ст. 64 п. 2)
    assert N.payment_due(2027, 1, True) == date(2027, 4, 26)
    # I кв. 2026: 25.04.2026 суббота -> 27.04.2026
    assert N.payment_due(2026, 1, True) == date(2026, 4, 27)
    # IV кв. 2026: 25.01.2027 понедельник, переноса нет
    assert N.payment_due(2026, 4, True) == date(2027, 1, 25)


def test_payment_due_transfer_general():
    # ст. 788 ч. 1: 25 число второго месяца; IV кв. 2028: 25.02.2029 воскресенье -> 26.02.2029
    assert N.payment_due(2028, 4) == date(2029, 2, 26)
    # сохранение: II кв. 2026 25.08.2026 вторник, III кв. 25.11.2026 среда
    assert N.payment_due(2026, 2) == date(2026, 8, 25)
    assert N.payment_due(2026, 3) == date(2026, 11, 25)
    # Р2-4-21 вариант А: без переноса
    assert N.payment_due(2028, 4, reading_2421='A') == date(2029, 2, 25)
    with pytest.raises(ValueError):
        N.payment_due(2028, 4, reading_2421='C')


def test_payment_due_quarter_range():
    # ст. 787: период - календарный квартал, квартала 5 и 0 нет
    assert N.payment_due(2026, 1) == date(2026, 5, 25)
    for q in (0, 5):
        with pytest.raises(ValueError):
            N.payment_due(2026, q)


# --- zero_rate_60_months (НК ст. 781 п. 3, ст. 782) ---

def test_zero_rate_start_date_checked():
    f = N.zero_rate_60_months
    # пп. 1) «начата после 31 декабря 2022 года»: начало 01.12.2022 ставки 0 не даёт, хотя флаг started_after_2022=True
    assert f(date(2023, 1, 1), date(2023, 1, 1), True, 10, True, False, False, None, 781) is True
    assert f(date(2022, 12, 1), date(2023, 1, 1), True, 10, True, False, False, None, 781) is False


def test_zero_rate_government_conditions():
    f = N.zero_rate_60_months
    assert f(date(2023, 1, 1), date(2023, 6, 1), True, 10, True, False, False, None, 781) is True
    assert f(date(2023, 1, 1), date(2023, 6, 1), True, 10, True, False, False, None, 781, government_conditions_met=False) is False
    assert f(date(2023, 1, 1), date(2023, 6, 1), True, 10, True, True, False, None, 782, government_conditions_met=False) is False


def test_zero_rate_notice_15_workdays():
    f = N.zero_rate_60_months
    s = date(2026, 3, 1)
    # ст. 781 п. 3 ч. 7: уведомление 06.02.2026, 15 рабочих дней (09.02-27.02) до перехода 01.03.2026: в срок
    assert f(s, s, True, 10, True, notice_date=date(2026, 2, 6)) is True
    # уведомление 20.02.2026: до 01.03.2026 только 5 рабочих дней (23.02-27.02): не в срок
    assert f(s, s, True, 10, True, notice_date=date(2026, 2, 20)) is False


def test_zero_rate_alienation_related_party():
    f = N.zero_rate_60_months
    # пп. 3): отчуждение взаимосвязанной стороне ставку 0 сохраняет, третьему лицу нет
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, False, False, False, None, 781, alienated_to_related=True) is True
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, False, False, False, None, 781) is False
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, False, True, False, None, 782, alienated_to_related=True) is True
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, False, True, False, None, 782) is False


def test_zero_rate_part5_letter():
    f = N.zero_rate_60_months
    # ч. 5 п. 3: запрет, если ВНР «снижается ниже 15 процентов»; ВНР ровно 15 в 2028 после превышения в 2027: пп. 2) соблюдён, ставка 0
    assert f(date(2026, 1, 1), date(2028, 3, 1), True, 15, True, False, False, 2027, 781) is True
    assert f(date(2026, 1, 1), date(2028, 3, 1), True, 14.9, True, False, False, 2027, 781) is False
    assert f(date(2026, 1, 1), date(2027, 3, 1), True, 15, True, False, False, 2027, 781) is False      # год превышения (ч. 4)
    assert f(date(2026, 1, 1), date(2028, 3, 1), True, 15, True, False, False, 2027, 781, irr_after_recalc='any') is False
    with pytest.raises(ValueError):
        f(date(2026, 1, 1), date(2028, 3, 1), True, 15, True, irr_after_recalc='буква')


def test_zero_rate_782_no_part5_no_split():
    f = N.zero_rate_60_months
    # ст. 782 частей 3-5 и последней части п. 3 ст. 781 не содержит
    assert f(date(2026, 1, 1), date(2028, 3, 1), True, 14, True, True, False, 2027, 782) is True
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, True, True, True, None, 782) is True
    # ст. 781: выделение из контракта ставку 0 исключает (сохранение)
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, True, False, True, None, 781) is False


def test_zero_rate_782_separate_accounting():
    f = N.zero_rate_60_months
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, True, True, False, None, 782) is True
    assert f(date(2026, 1, 1), date(2026, 6, 1), True, 10, True, True, False, None, 782, separate_accounting=False) is False


# --- coal_coefficient (НК ст. 781, пп. 1)-8) части о коэффициенте 0,01) ---

def test_coal_case_features():
    f = N.coal_coefficient
    assert f(True) == 0.01 and f(False) == 1.0                                       # прежнее поведение
    assert f(True, case_no=1) == 0.01
    assert f(True, case_no=1, party_natural_monopoly=False) == 1.0                   # не субъект естественной монополии
    assert f(True, case_no=1, party_regulated_services=False) == 1.0                 # уголь не для регулируемых услуг
    assert f(True, case_no=2, party_regulated_services=False) == 1.0                 # покупатель оказывает другие услуги
    assert f(True, case_no=6, party_energy_producer=False) == 1.0                    # котельная не энергопроизводящей организации
    assert f(True, case_no=5, party_energy_producer=False) == 0.01                   # собственные нужды (пп. 5)
    assert f(True, case_no=7, for_energy_production=False) == 1.0                    # покупка для перепродажи
    assert f(True, case_no=8, processing_in_rk=False) == 1.0                         # переработка за пределами РК
    with pytest.raises(ValueError):
        f(True, case_no=9)


# --- gold_rate, rate, uranium_rate: забалансовые запасы и п. 3 (НК ст. 781 п. 1, п. 3) ---

ZR = dict(industrial_start=date(2026, 1, 1), month=date(2026, 6, 1), started_after_2022=True, irr_pct=10, right_not_alienated=True)


def test_gold_rate_offbalance():
    assert N.gold_rate(3000) * 100 == pytest.approx(8)                               # таблица пп. 3): до 3 000 включительно 8%
    assert N.gold_rate(3000, offbalance=True) == 0.0                                 # забалансовые, не реализованы: 0%
    assert N.gold_rate(3000, offbalance=True, offbalance_sold=True) * 100 == pytest.approx(8)


def test_gold_rate_zero_rate_p3():
    assert N.gold_rate(3000, zero_rate_60=ZR) == 0.0
    assert N.gold_rate(3000, zero_rate_60=dict(ZR, irr_pct=15)) == 0.0              # пп. 2) «не превышает 15»
    assert N.gold_rate(3000, zero_rate_60=dict(ZR, irr_pct=15.01)) * 100 == pytest.approx(8)
    assert N.gold_rate(3000, zero_rate_60=dict(ZR, industrial_start=date(2022, 6, 1), month=date(2023, 6, 1))) * 100 == pytest.approx(8)
    assert N.gold_rate(3000, zero_rate_60=dict(ZR, right_not_alienated=False)) * 100 == pytest.approx(8)


def test_rate_zero_rate_p3():
    assert N.rate('copper') * 100 == pytest.approx(8.55)
    assert N.rate('copper', zero_rate_60=ZR) == 0.0
    assert N.rate('copper', zero_rate_60=dict(ZR, started_after_2022=False)) * 100 == pytest.approx(8.55)
    assert N.rate('copper', zero_rate_60=dict(ZR, irr_pct=16)) * 100 == pytest.approx(8.55)
    assert N.rate('copper', zero_rate_60=dict(ZR, right_not_alienated=False, alienated_to_related=True)) == 0.0
    # прочее нерудное: при ставке 0% по п. 3 минимум строки 13 не применяется
    assert N.ndpi('other_nonmetal', 100_000, 1000, zero_rate_60=ZR) == 0.0
    assert N.ndpi('other_nonmetal', 100_000, 1000) == 86_500


def test_uranium_rate_offbalance_and_p3():
    assert N.uranium_rate(1100, 60, 'highest') * 100 == pytest.approx(9.0)           # 1 001-2 000 т: 9%
    assert N.uranium_rate(1100, 60, 'highest', offbalance=True) == 0.0
    assert N.uranium_rate(1100, 60, 'highest', offbalance=True, offbalance_sold=True) * 100 == pytest.approx(9.0)
    assert N.uranium_rate(1100, 60, 'highest', zero_rate_60=ZR) == 0.0
    assert N.uranium_rate(1100, 60, 'highest', zero_rate_60=dict(ZR, irr_pct=20)) * 100 == pytest.approx(9.0)
    with pytest.raises(ValueError):
        N.uranium_rate(1100, 60, 'max', offbalance=True)


# --- low_profit_option (НК ст. 781 п. 2 ч. 2) ---

def test_low_profit_actual_criteria():
    assert N.low_profit_option(4.0, True) is True
    assert N.low_profit_option(4.0, True, criteria_met_actual=True) is True
    # по итогам года критерии фактически не соблюдены: перерасчёт по ставкам п. 1, права нет
    assert N.low_profit_option(4.0, True, criteria_met_actual=False) is False


# --- water_tax (НК ст. 785, пп. 1)-5) освобождений; ст. 786 п. 2) ---

def test_water_tax_exemptions():
    # общая ставка 0,003 МРП x 4 325 x 1 000 м3 = 12 975
    assert N.water_tax({'general': 1000}) == pytest.approx(12_975)
    assert N.water_tax({'general': 1000}, reinjection=True) == 0                      # пп. 1)
    assert N.water_tax({'general': 1000}, utilization=True) == 0                      # пп. 2)
    assert N.water_tax({'general': 1000}, mine_discharge=True) == 0                   # пп. 3)
    assert N.water_tax({'general': 1000}, individual_own_plot=True) == 0              # пп. 4)
    assert N.water_tax({'general': 1000}, individual_own_plot=True, business_use=True) == pytest.approx(12_975)
    assert N.water_tax({'general': 1000}, state_body_own_needs=True) == 0             # пп. 5)


# --- period_end (НК ст. 787, ст. 74 п. 2) ---

def test_period_end_liquidation():
    assert N.period_end(2026, 2) == date(2026, 6, 30)
    # ликвидационная отчётность 15.05.2026: период с 01.04.2026 по 15.05.2026
    assert N.period_end(2026, 2, liquidation_report_date=date(2026, 5, 15)) == date(2026, 5, 15)
    with pytest.raises(ValueError):
        N.period_end(2026, 2, liquidation_report_date=date(2026, 7, 1))
    with pytest.raises(ValueError):
        N.period_end(2026, 5)
