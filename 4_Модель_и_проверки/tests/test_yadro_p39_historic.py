"""Пачка p39: платёж по возмещению исторических затрат (nk/subsoil/historic.py::schedule), правки по карточке перепроверки."""
from datetime import date

import pytest

from nk.subsoil.historic import schedule


def test_lump_due_workday_kept():
    # НК ст. 769 п. 1 пп. 1): 10 000 000 <= 10 000 x 4 325; добыча с 2025: 10.04.2026 (пятница)
    assert schedule(10_000_000, 4325, 2025, 40)['due'] == date(2026, 4, 10)


def test_lump_due_moved_from_saturday():
    # 10.04.2027 суббота -> 12.04.2027 (НК ст. 64 п. 2 ч. 2)
    assert schedule(10_000_000, 4325, 2026, 40) == {'kind': 'lump', 'due': date(2027, 4, 12), 'amount': 10_000_000}


def test_quarterly_keeps_amounts():
    # НК ст. 769 п. 1 пп. 2): 200 000 000 > 43 250 000; доля max(200 000 000 / 40, 2 500 x 4 325 = 10 812 500) = 10 812 500;
    # кварталов ceil(200 000 000 / 10 812 500) = 19; последняя 200 000 000 - 18 x 10 812 500 = 5 375 000
    assert schedule(200_000_000, 4325, 2026, 40) == {'kind': 'quarterly', 'installment': 10_812_500.0, 'quarters': 19, 'last': 5_375_000.0}


def test_quarterly_first_due_q1():
    # добыча с 15.02.2026 (I квартал): первая доля не позднее 25.05.2026 (понедельник), вторая 25.08.2026
    s = schedule(200_000_000, 4325, 2026, 40, production_start=date(2026, 2, 15))
    assert s['first_due'] == date(2026, 5, 25) and s['dues'][1] == date(2026, 8, 25) and len(s['dues']) == 19


def test_quarterly_first_due_r2_4_10():
    # ст. 769 п. 1 ч. 1, Р2-4-10: лицензия 01.03.2026, добыча 01.09.2026: А с 01.09.2026 (III квартал) 25.11.2026; Б с 01.03.2026 (I квартал) 25.05.2026
    kw = dict(production_start=date(2026, 9, 1), license_issued=date(2026, 3, 1))
    assert schedule(200_000_000, 4325, 2026, 40, **kw)['first_due'] == date(2026, 11, 25)
    assert schedule(200_000_000, 4325, 2026, 40, start_reading='B', **kw)['first_due'] == date(2026, 5, 25)


def test_pre_2009_needs_production_before_2009():
    # ст. 769 п. 1 ч. 2: добыча с 2010 года: МРП 2009 не применяется; 13 000 000 <= 10 000 x 4 325: единовременно
    assert schedule(13_000_000, 4325, 2010, 40, 1273, 'A')['kind'] == 'lump'


def test_pre_2009_needs_contract_before_2009():
    # контракт заключён после 01.01.2009: ч. 2 не применяется, единовременно
    assert schedule(13_000_000, 4325, 2008, 40, 1273, 'A', contract_before_2009=False)['kind'] == 'lump'
    # оба признака: 13 000 000 > 10 000 x 1 273 = 12 730 000: квартальный график по МРП 2009
    assert schedule(13_000_000, 4325, 2008, 40, 1273, 'A')['kind'] == 'quarterly'


def test_small_old_reading_value_error():
    assert schedule(6_365_000, 4325, 2008, 40, 1273, 'A')['kind'] == 'lump'
    with pytest.raises(ValueError):
        schedule(6_365_000, 4325, 2008, 40, 1273, 'Б')


def test_exploration_only_no_payment():
    # ст. 769 п. 3: разведка без последующей добычи: платёж не уплачивается
    assert schedule(10_000_000, 4325, 2026, 40, exploration_only_contract=True) is None
