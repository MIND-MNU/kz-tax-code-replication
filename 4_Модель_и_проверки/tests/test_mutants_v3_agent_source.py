"""В3-34 п. 3 (запуск 26 исполнителя 7): выжившие мутанты nk/ipn/agent_source.py (прогон 07.12.2026: 158 мест, 19 выжили).
Оговорки ст. 429-436 действуют только на свои подпункты; суммы по нормам."""
from datetime import date

import pytest

from nk.ipn.agent_source import agent_return_deadline, reduction_unconditional as R, taxable_at_source as T


def test_customs_officer_only_429_1_2():
    assert R(429, 1, 100, customs_officer=True) == 0 and R(429, 2, 100, customs_officer=True) == 0   # НК ст. 429 пп. 1), 2)
    assert R(429, 3, 100, customs_officer=True) == 100                  # другие подпункты оговорки не имеют
    assert R(429, 1, 100, customs_officer=False) == 100 and R(429, 2, 100) == 100


def test_conditions_only_429_4_8():
    assert R(429, 4, 100, conditions_met=False) == 0 and R(429, 8, 100, conditions_met=False) == 0   # ст. 429 пп. 4), 8) ч. 2
    assert R(429, 5, 100, conditions_met=False) == 100 and R(429, 9, 100, conditions_met=False) == 100
    assert R(429, 4, 100, conditions_met=True) == 100 and R(429, 8, 100) == 100


def test_436_excluded_payer_and_wages():
    assert R(436, 5, 100, excluded_payer=True) == 0 and R(436, 6, 100, excluded_payer=True) == 100       # ст. 436 пп. 5)
    assert R(436, 5, 100, excluded_payer=False) == 100
    assert R(436, 8, 100, is_wages=True) == 0 and R(436, 7, 100, is_wages=True) == 100                  # пп. 8)
    assert R(436, 8, 100, is_wages=False) == 100


def test_catalog_boundaries():
    assert R(436, 1, 100) == 100                          # пп. 1) в перечне
    with pytest.raises(KeyError):
        R(436, 2, 100)                                    # пп. 2) и 3) не входят
    with pytest.raises(KeyError):
        R(433, 3, 100)                                    # ст. 433 только пп. 1), 2)
    assert R(433, 2, 100) == 100


def test_zero_floors_exact():
    assert R(436, 9, 100, moral_damage=500) == 0.0        # пп. 9): моральный вред больше суммы: ровно 0
    assert R(436, 9, 100, moral_damage=30) == 70 and R(436, 9, 100) == 100      # моральный вред по умолчанию 0
    assert R(433, 1, 10_000_000, social_support=True, social_support_already=10**9) == 0.0   # лимит 647 МРП исчерпан
    assert T('other', 100, reductions=200) == 0.0 and T('worker', 100) == 100   # значения по умолчанию нулевые
    assert T('gph', 100, 10, 20, 30, 40) == 0.0 and T('gph', 200, 10, 20, 30, 40) == 100
    assert T('pension', 100, reductions=5) == 95 and T('insurance', 100, social_deduction=7) == 93


def test_agent_return_deadline_months():
    assert agent_return_deadline(date(2026, 3, 31)) == date(2026, 5, 15)
    assert agent_return_deadline(date(2026, 9, 30), reading_64='A') == date(2026, 11, 15)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert agent_return_deadline(date(2026, 9, 30)) == date(2026, 11, 16)   # 15.11.2026 воскресенье
    assert agent_return_deadline(date(2026, 10, 31)) == date(2026, 12, 15)   # второй месяц после октября: декабрь, не следующий год
    assert agent_return_deadline(date(2026, 11, 30)) == date(2027, 1, 15)
    assert agent_return_deadline(date(2026, 12, 31)) == date(2027, 2, 15)


def test_dr_remit_deadline_weekend_shift_one_day():
    """НК ст. 64 п. 2 ч. 2: воскресенье переносится на понедельник (+1 день), суббота тоже на понедельник (+2)."""
    from nk.ipn.agent_source import dr_remit_deadline
    assert dr_remit_deadline(date(2026, 12, 6), 'A') == date(2026, 12, 7)    # воскресенье -> понедельник, не вторник
    assert dr_remit_deadline(date(2026, 12, 5), 'A') == date(2026, 12, 7)    # суббота -> понедельник
