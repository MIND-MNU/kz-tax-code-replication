"""Правки ядра по сплошной перепроверке, пачка p12: nk/ipn/agent_source.py, nk/ipn/asset_declaration.py.
Ожидаемые числа считаются по тексту норм (sources/nk), а не вызовом той же функции."""
from datetime import date

import pytest

from nk.ipn.agent_source import reduction_unconditional as ru

MRP = 4325  # sources/budget2026_rus.txt, ст. 8


# --- reduction_unconditional: НК ст. 429 пп. 8), строки «расхождение» ---

def test_429_8_limit_12_mrp():
    # НК ст. 429 пп. 8): «в пределах 12-кратного размера МРП»: 12 * 4 325 = 51 900
    assert ru(429, 8, 51_900) == 51_900
    assert ru(429, 8, 51_901) == 51_900
    assert ru(429, 8, 100_000, mrp=4325.0) == 51_900
    assert ru(429, 8, 100_000, mrp=5000.0) == 60_000      # 12 * 5 000


def test_429_8_minus_social_payment():
    # НК ст. 429 пп. 8): «за вычетом суммы социальной выплаты»: 40 000 - 20 000 = 20 000
    assert ru(429, 8, 40_000) == 40_000
    assert ru(429, 8, 40_000, social_payment=20_000) == 20_000
    assert ru(429, 8, 40_000, conditions_met=False) == 0    # ч. 2 пп. 8): нет условия в договоре или акте


# --- reduction_unconditional: «не закодировано»: условия вида выплаты по подпункту ---

PACK_KEYS = [(429, i) for i in range(1, 10)] + [(430, i) for i in range(1, 5)] + [(431, i) for i in range(1, 5)] + \
    [(432, i) for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15)] + [(433, 2)] + [(434, i) for i in range(1, 7)] + \
    [(435, i) for i in (1, 2, 4, 5)] + [(436, i) for i in (1, 4, 5, 6, 7, 10)]


@pytest.mark.parametrize('key', PACK_KEYS)
def test_sub_conditions(key):
    # Условие подпункта выполнено: уменьшение на всю сумму (для ст. 429 пп. 8) сумма в пределах 12 МРП); не выполнено: 0
    assert ru(*key, 40_000) == 40_000
    assert ru(*key, 40_000, sub_conditions_met=False) == 0


LIMIT_KEYS = [(431, 4), (432, 3), (432, 10), (432, 12), (432, 14), (432, 15), (434, 1)]


@pytest.mark.parametrize('key', LIMIT_KEYS)
def test_legal_limit(key):
    # «в размерах, установленных законодательством»: выплата 100 000 при размере 60 000 уменьшает доход на 60 000
    assert ru(*key, 100_000, legal_limit=60_000) == 60_000
    assert ru(*key, 50_000, legal_limit=60_000) == 50_000
    assert ru(*key, 100_000) == 100_000


def test_legal_limit_not_for_other_subs():
    with pytest.raises(ValueError):
        ru(436, 1, 100_000, legal_limit=60_000)


def test_429_3_until_2029():
    # НК ст. 848 п. 2 пп. 3): подпункт 3) статьи 429 действует до 1 января 2029 года
    assert ru(429, 3, 100_000, year=2026) == 100_000
    assert ru(429, 3, 100_000, year=2028) == 100_000
    assert ru(429, 3, 100_000, year=2029) == 0
    assert ru(429, 3, 100_000, sub_conditions_met=False) == 0   # работодатель не участник «Астана Хаб»


def test_430_1_razvilka_97():
    # Р3.9-97: банк в РК не второго уровня: А (русский текст) 0, Б (каз. текст, строка 7509) вся сумма
    assert ru(430, 1, 1_000_000, bank_second_tier=False) == 0
    assert ru(430, 1, 1_000_000, bank_second_tier=False, reading_97='B') == 1_000_000
    assert ru(430, 1, 1_000_000) == 1_000_000
    with pytest.raises(ValueError):
        ru(430, 1, 1_000_000, reading_97='C')


def test_kept_behaviour():
    # строки «совпало»: прежние оговорки
    assert ru(429, 1, 100, customs_officer=True) == 0
    assert ru(436, 9, 3_000_000, moral_damage=1_000_000) == 2_000_000
    assert ru(433, 1, 3_000_000, social_support=True) == 2_798_275      # 647 * 4 325
    assert ru(436, 11, 100, child_age=16) == 0


# --- dr_remit_deadline: НК ст. 354 п. 3, защита переключателя Р3.5-14 ---

def test_dr_remit_deadline_reading_guard():
    from nk.ipn.agent_source import dr_remit_deadline
    assert dr_remit_deadline(date(2026, 1, 15), 'A') == date(2026, 1, 15)    # четверг, день выплаты (ст. 683 п. 1 пп. 1))
    assert dr_remit_deadline(date(2026, 1, 15), 'B') == date(2026, 2, 25)    # 31.01 + 25 дней, среда
    with pytest.raises(ValueError):
        dr_remit_deadline(date(2026, 1, 15), 'C')


# --- reduction_vocational: НК ст. 432 вводная часть, пп. 13) ---

def test_vocational_state_budget_only():
    from nk.ipn.agent_source import reduction_vocational
    # за счёт бюджета: min(80 000, 12 * 4 325 = 51 900) = 51 900 (вариант Б Р3.9-98)
    assert reduction_vocational(80_000, 4325, 'B') == 51_900
    # из собственных средств работодателя: ст. 432 не применяется, 0
    assert reduction_vocational(80_000, 4325, 'B', from_state_budget=False) == 0
    assert reduction_vocational(51_900, 4325, 'A') == 51_900


# --- dr_dividend_withheld: НК ст. 354 п. 1, 3, ст. 363 пп. 1), 3), ст. 682 ---

def test_dr_dividend_scale_p1():
    from nk.ipn.agent_source import dr_dividend_withheld as f
    # ст. 363 пп. 1): 8 500 * 4 325 = 36 762 500; до порога 10%
    assert f(36_762_500, True, False, False, 'p1') == pytest.approx(3_676_250)
    # 40 000 000: 3 676 250 + 15% * (40 000 000 - 36 762 500 = 3 237 500) = 3 676 250 + 485 625 = 4 161 875
    assert f(40_000_000, True, False, False, 'p1') == pytest.approx(4_161_875)
    assert f(1_000_000, True, False, False, 'p1') == pytest.approx(100_000)


def test_dr_dividend_scale_p3():
    from nk.ipn.agent_source import dr_dividend_withheld as f
    # ст. 363 пп. 3): 230 000 * 4 325 = 994 750 000; 5% = 49 737 500
    assert f(994_750_000, True, False, False, 'p3') == pytest.approx(49_737_500)
    # 1 000 000 000: 49 737 500 + 15% * 5 250 000 = 49 737 500 + 787 500 = 50 525 000
    assert f(1_000_000_000, True, False, False, 'p3') == pytest.approx(50_525_000)


def test_dr_dividend_rate_variant_guard():
    from nk.ipn.agent_source import dr_dividend_withheld as f
    with pytest.raises(ValueError):
        f(1_000_000, True, False, False, 'p2')


def test_dr_dividend_p1_conditions():
    from nk.ipn.agent_source import dr_dividend_withheld as f
    # нет списка, документа о резидентстве, документ позже срока ст. 705 п. 3, список не от депозитарной организации: п. 3, 15%
    assert f(1_000_000, True, False, False, 'p1', p1_conditions_met=False) == pytest.approx(150_000)
    assert f(1_000_000, False, True, False, 'p1', p1_conditions_met=False) == pytest.approx(150_000)   # и при Р3.5-8 Б


def test_dr_dividend_682():
    from nk.ipn.agent_source import dr_dividend_withheld as f
    assert f(1_000_000, False, False, False, 'p1') == pytest.approx(150_000)                         # ст. 682 п. 1 пп. 5)
    assert f(1_000_000, False, False, False, 'p1', holds_25pct=True) == pytest.approx(50_000)       # пп. 6): 5% до 230 000 МРП
    assert f(1_000_000, False, False, False, 'p1', preferential_state=True) == pytest.approx(200_000)  # п. 2: 20%
    assert f(1_000_000, False, False, False, 'p1', issuer_astana_hub=True) == pytest.approx(50_000)    # п. 3: 5%
    assert f(1_000_000, False, False, False, 'p1', issuer_astana_hub=True, year=2029) == pytest.approx(150_000)  # ст. 848 п. 2 пп. 3)
    with pytest.raises(ValueError):
        f(1_000_000, False, False, False, 'p1', issuer_astana_hub=True, preferential_state=True)


def test_dr_dividend_year_scale_prior():
    from nk.ipn.agent_source import dr_dividend_withheld as f
    # шкала за календарный год: до выплаты 36 000 000 уже обложено; выплата 1 000 000: 762 500 * 10% + 237 500 * 15% = 76 250 + 35 625 = 111 875
    assert f(1_000_000, True, prior_div_year=36_000_000) == pytest.approx(111_875)


# --- asset_declaration.deadline: НК ст. 424, перенос по ст. 64 п. 2 ---

def test_asset_declaration_deadline_workday():
    from nk.ipn.asset_declaration import deadline
    assert deadline(2028, False, 'A') == date(2028, 9, 15)     # пятница
    assert deadline(2029, False, 'A') == date(2029, 9, 17)     # 15.09.2029 суббота -> понедельник
    assert deadline(2030, False, 'A') == date(2030, 9, 16)     # 15.09.2030 воскресенье -> понедельник
    assert deadline(2029, False, 'B') == date(2029, 9, 14)     # пятница
    assert deadline(2030, False, 'B') == date(2030, 9, 16)     # 14.09.2030 суббота -> понедельник
    assert deadline(2026) == date(2026, 9, 15) and deadline(2026, True) is None
