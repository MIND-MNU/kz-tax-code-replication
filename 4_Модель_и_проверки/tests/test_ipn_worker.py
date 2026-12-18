"""Тесты ИПН работника. Числа посчитаны вручную по тексту норм, расчёт в комментариях.
МРП 4325, МЗП 85000. Базовый вычет в месяц 30 x 4325 = 129 750 (НК ст. 403). Порог шкалы 8500 x 4325 = 36 762 500 (ст. 363 пп. 1)."""
import pytest
from nk.ipn.worker import (opv, vosms, ipn_scale, base_deduction_cum, social_deduction, withhold_year)

A = pytest.approx


def year_tax(gross, **kw):
    return sum(r.ipn_withheld for r in withhold_year(gross, **kw))


# --- отдельные нормы ---
@pytest.mark.parametrize('g,exp', [
    (0, 0), (100000, 10000),
    (4250000, 425000),   # ровно 50 МЗП = 4 250 000, 10% = 425 000 (Соцкодекс ст. 249 п.1 пп.1)
    (5000000, 425000),   # выше потолка 50 МЗП
])
def test_opv(g, exp):
    assert opv(g) == A(exp)


@pytest.mark.parametrize('g,exp', [
    (0, 0), (100000, 2000),
    (1700000, 34000),    # 20 МЗП = 1 700 000, 2% = 34 000 (ОСМС ст. 28 п. 5-2)
    (1700001, 34000), (5000000, 34000),
])
def test_vosms(g, exp):
    assert vosms(g) == A(exp)


@pytest.mark.parametrize('t,exp', [
    (-5, 0), (0, 0), (1000000, 100000),
    (36762500, 3676250),          # граница: 10% x 36 762 500
    (36762501, 3676250.15),       # превышение 1 тг облагается 15%
    (40000000, 3676250 + 0.15 * 3237500),   # 3 676 250 + 485 625 = 4 161 875
])
def test_scale(t, exp):
    assert ipn_scale(t) == A(exp)


def test_base_deduction():
    assert base_deduction_cum(1) == 129750
    assert base_deduction_cum(12) == 1557000      # 12 x 129 750 = 360 x 4325
    assert base_deduction_cum(13) == 1557000      # потолок 360 МРП
    assert base_deduction_cum(5, applied=False) == 0


def test_social_deduction():
    assert social_deduction('inv12') == 21625000   # 5000 x 4325
    assert social_deduction('other') == 3814650    # 882 x 4325
    assert social_deduction(None) == 0


# --- годовой расчёт: ИПН за год = 1,2 x (0,88 g - 129750) при g без потолков ---
@pytest.mark.parametrize('g,exp', [
    (100000, 0),          # 88 000 < 129 750, налога нет
    (150000, 2700),       # 12 x (132 000 - 129 750) = 27 000 -> 10% = 2 700
    (200000, 55500),      # 12 x (176 000 - 129 750) = 555 000 -> 55 500
    (250000, 108300),     # 12 x (220 000 - 129 750) = 1 083 000
    (300000, 161100),     # 12 x (264 000 - 129 750) = 1 611 000
    (400000, 266700),     # 12 x (352 000 - 129 750) = 2 667 000
    (500000, 372300),     # 12 x (440 000 - 129 750) = 3 723 000
    (1000000, 900300),    # 12 x (880 000 - 129 750) = 9 003 000
    (2000000, 1963500),   # ВОСМС с потолка 34 000, ОПВ 200 000: (2 000 000-234 000-129 750) x 12 = 19 635 000
])
def test_year_flat(g, exp):
    assert year_tax([g] * 12) == A(exp)


def test_year_top_scale():
    # 5 000 000 в месяц: ОПВ 425 000, ВОСМС 34 000, вычет 129 750 -> 4 411 250 в месяц, за год 52 935 000
    # налог: 3 676 250 + 15% x (52 935 000 - 36 762 500 = 16 172 500) = 3 676 250 + 2 425 875 = 6 102 125
    assert year_tax([5000000] * 12) == A(6102125)


def test_single_month_over_threshold():
    # 40 000 000: ОПВ 425 000, ВОСМС 34 000, вычет 129 750 -> 39 411 250
    # 3 676 250 + 15% x 2 648 750 = 3 676 250 + 397 312,5 = 4 073 562,5
    assert year_tax([40000000]) == A(4073562.5)


def test_half_year():
    # 6 мес. по 300 000: 6 x 134 250 = 805 500 -> 80 550
    assert year_tax([300000] * 6) == A(80550)


def test_no_base_deduction():
    # без базового вычета: 300 000 - 30 000 - 6 000 = 264 000, x12 = 3 168 000 -> 316 800
    assert year_tax([300000] * 12, base_applied=False) == A(316800)


def test_social_inv12_zero():
    # g = 1 000 000: 9 003 000 - 21 625 000 < 0
    assert year_tax([1000000] * 12, social_group='inv12') == 0


def test_social_inv12_partial():
    # было: ВОСМС с потолка 34 000 в вычете, налог 881 000; по норме лицо с инвалидностью от ВОСМС освобождено (закон об ОСМС
    # ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12); НК ст. 402 «исчисленные»): g = 3 000 000: ОПВ 300 000, ВОСМС 0; в месяц
    # 3 000 000 - 300 000 - 129 750 = 2 570 250, за год 30 843 000; минус 21 625 000 = 9 218 000 -> 921 800
    assert year_tax([3000000] * 12, social_group='inv12') == A(921800)


def test_social_other_zero():
    # g = 300 000: 1 611 000 - 3 814 650 < 0
    assert year_tax([300000] * 12, social_group='other') == 0


def test_social_other_partial():
    # g = 1 000 000: 9 003 000 - 3 814 650 = 5 188 350 -> 518 835
    assert year_tax([1000000] * 12, social_group='other') == A(518835)


# --- развилка Р-1 ---
def test_r1_cumulative():
    # [100 000, 500 000]. Месяц 1: 100 000 - 12 000 - 129 750 < 0 -> 0.
    # Месяц 2: 600 000 - 72 000 - 259 500 = 268 500 -> 26 850
    assert year_tax([100000, 500000]) == A(26850)


def test_r1_monthly():
    # Месяц 1 вычет не больше 88 000. Месяц 2: 88 000 + 129 750 = 217 750; 600 000 - 72 000 - 217 750 = 310 250 -> 31 025
    assert year_tax([100000, 500000], base_mode='monthly') == A(31025)


def test_r1_same_when_stable():
    assert year_tax([300000] * 12, base_mode='monthly') == A(161100)


# --- свойства ---
def test_cumulative_withholding_monthly_equal():
    r = withhold_year([300000] * 12)
    assert all(m.ipn_withheld == A(13425) for m in r)   # 10% x 134 250


def test_net_identity():
    for m in withhold_year([123456, 654321, 2500000]):
        assert m.net == A(m.gross - m.opv - m.vosms - m.ipn_withheld)


def test_month1_numbers():
    m = withhold_year([300000])[0]
    assert (m.opv, m.vosms, m.deductions_cum, m.taxable_cum, m.ipn_withheld) == A((30000, 6000, 165750, 134250, 13425))


def test_opv_base_all_income_forms():
    """Соцкодекс ст. 248 п. 8: в базу ОПВ входит весь доход в деньгах и иной (функция opv берёт суммарный доход)."""
    from nk.ipn.worker import opv
    assert opv(300_000 + 50_000) == pytest.approx(0.1 * 350_000)


def test_a96_withhold_reductions_ст441():
    """Работник участника «Астана Хаб»: уменьшение на весь доход (ст. 400 п. 1 пп. 17)): ИПН 0."""
    r = withhold_year([1000000] * 2, monthly_reductions=[1000000, 1000000])
    assert all(x.ipn_withheld == 0 for x in r)
    r2 = withhold_year([1000000] * 2)
    assert r2[0].ipn_withheld > 0
