"""Правки ядра по итогам перепроверки (пачка p22): nk/kpn2/cfc_reductions.py, nk/kpn2/cfc_status.py.
Ожидаемые значения по тексту норм (ссылки в комментариях)."""
import pytest

from nk.kpn2 import cfc_reductions as r
from nk.kpn2 import cfc_status as c


# --- period_adjustment: НК ст. 335 п. 6, ст. 358 п. 1 ---

def test_period_adjustment_loss_period_is_zero():
    # ст. 335 п. 6: Пн, Пн+1 «положительная величина финансовой прибыли»: убыток -1 200 000 даёт 0; 0 × 3/12 + 2 400 000 × 9/12 = 1 800 000
    assert r.period_adjustment(-1_200_000, 2_400_000, 3, 9, 12) == 1_800_000
    # сохранение: 1 200 000 × 3/12 + 2 400 000 × 9/12 = 300 000 + 1 800 000 = 2 100 000
    assert r.period_adjustment(1_200_000, 2_400_000, 3, 9, 12) == 2_100_000


def test_period_adjustment_zero_period_and_more_than_12_months():
    # НП(СН)3 = 0: знаменатель нормы, такого периода нет
    with pytest.raises(ValueError):
        r.period_adjustment(1_200_000, 2_400_000, 3, 9, 0)
    # ст. 358 п. 1: налоговый период календарный год; 6 + 9 = 15 месяцев в него не входят
    with pytest.raises(ValueError):
        r.period_adjustment(1_200_000, 2_400_000, 6, 9, 12)


def test_period_adjustment_r3_9_335_1_variants():
    # Р3.9-335-1: прибыль 60 000 000 (период 6 мес.) и 120 000 000 (период 12 мес.), в налоговый период по 6 месяцев
    p1, p2 = 60_000_000, 120_000_000
    assert r.period_adjustment(p1, p2, 6, 6, 12) == 90_000_000                               # А: 60 × 6/12 + 120 × 6/12
    assert r.period_adjustment(p1, p2, 6, 6, 6) == 180_000_000                               # Б: 60 × 6/6 + 120 × 6/6
    assert r.period_adjustment(p1, p2, 6, 6, 6, foreign_period_months_2=12) == 120_000_000   # В: 60 × 6/6 + 120 × 6/12


# --- group_dividends_reduction: НК ст. 335 п. 5 пп. 5), 10), п. 11 пп. 5), ст. 332 п. 3 пп. 22), 23) ---

def test_group_dividends_reduction_new_conditions():
    # сохранение: пп. 5) при выполненном условии части второй: уменьшение 1 000 000 (Пдн 3 000 000)
    assert r.group_dividends_reduction(3_000_000, 1_000_000, 0, 'B', True, False, False) == 1_000_000
    # п. 5 вводная часть «при наличии подтверждающих документов» (п. 11 пп. 5)): без документов 0
    assert r.group_dividends_reduction(3_000_000, 1_000_000, 0, 'B', True, False, False, has_documents=False) == 0
    # п. 5 последняя часть: КИК в государстве с льготным налогообложением: 0
    assert r.group_dividends_reduction(3_000_000, 1_000_000, 0, 'B', True, False, False, haven_registered=True) == 0
    # пп. 5): плательщик дивидендов вне единой организационной структуры консолидированной группы (ст. 332 п. 3 пп. 23)): 0
    assert r.group_dividends_reduction(3_000_000, 1_000_000, 0, 'B', True, False, False, payer_in_group=False) == 0
    # ст. 332 п. 3 пп. 22): КИК не «иностранная компания»: пп. 5) и 10) к дивидендам от КИК не применяются: 0
    assert r.group_dividends_reduction(3_000_000, 1_000_000, 0, 'B', True, False, False, payer_is_cfc=True) == 0
    # те же признаки для пп. 10)
    assert r.group_dividends_reduction(3_000_000, 0, 1_000_000, 'B', False, False, True) == 1_000_000
    assert r.group_dividends_reduction(3_000_000, 0, 1_000_000, 'B', False, False, True, payer_is_cfc=True) == 0


# --- direct_coefficient: НК ст. 335 п. 8 ч. 1; развилка Р3.9-335-2 ---

def test_direct_coefficient_bounds():
    # Х доля в процентах: от 0 до 100
    assert r.direct_coefficient(100) == 1.0 and r.direct_coefficient(20) == 0.2
    with pytest.raises(ValueError):
        r.direct_coefficient(150)
    with pytest.raises(ValueError):
        r.direct_coefficient(-10)


def test_direct_coefficient_control_reading():
    # Р3.9-335-2: доля участия 10 процентов и контроль по соглашению: А Д = 0,1; Б Д = 1,0
    assert r.direct_coefficient(10) == 0.1
    assert r.direct_coefficient(10, has_control=True) == 0.1
    assert r.direct_coefficient(10, has_control=True, control_reading='B') == 1.0
    assert r.direct_coefficient(10, control_reading='B') == 0.1          # без контроля чтение не влияет
    with pytest.raises(ValueError):
        r.direct_coefficient(10, has_control=True, control_reading='C')


# --- nominal_rate: НК ст. 332 п. 3 пп. 14), 15) ---

def test_nominal_rate_special_regime_and_kinds():
    # сохранение: общая ставка 10 процентов
    assert c.nominal_rate([0.10]) == 0.10
    # пп. 15) ч. 2: «без учета специальных налоговых режимов и других льгот»: льготная 10 при общей 20: 20
    assert c.nominal_rate([0.10], special_regime=True, general_levels=[0.20]) == 0.20
    with pytest.raises(ValueError):
        c.nominal_rate([0.10], special_regime=True)
    # пп. 14): налог на сверхприбыль налогом на прибыль не является: 20 + (10 не в счёт) = 20; местный налог на прибыль: 30
    assert c.nominal_rate([0.20, 0.10], level_kinds=['profit', 'excess_profit']) == 0.20
    assert c.nominal_rate([0.20, 0.10], level_kinds=['profit', 'subsoil_special']) == 0.20
    assert c.nominal_rate([0.20, 0.10], level_kinds=['profit', 'profit']) == pytest.approx(0.30)
    with pytest.raises(ValueError):
        c.nominal_rate([0.20, 0.10], level_kinds=['profit', 'vat'])
    with pytest.raises(ValueError):
        c.nominal_rate([0.20, 0.10], level_kinds=['profit'])
