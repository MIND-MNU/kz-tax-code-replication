"""Пачка p39: текущие платежи получателя от имени государства (nk/subsoil/in_kind.py::current_payments)."""
from datetime import date

import pytest

from nk.subsoil.in_kind import current_payments


def test_amount_kept():
    # НК ст. 818 п. 7 ч. 3: 1 000 000 000 - 40 000 000 = 960 000 000
    assert current_payments(1_000_000_000, 40_000_000, 'A') == 960_000_000


def test_due_q1_2026():
    # ст. 818 п. 7 ч. 1: за I квартал 2026 не позднее 25.05.2026 (понедельник)
    r = current_payments(1_000_000_000, 40_000_000, 'A', year=2026, quarter=1)
    assert r == {'amount': 960_000_000, 'due': date(2026, 5, 25), 'report_year': 2026, 'report_quarter': 1}


def test_due_q1_prior_period_minerals():
    # ст. 818 п. 7 ч. 2, п. 8: I квартал 2027 по ископаемым 2026 года: доп. расчёт за IV квартал 2026,
    # срок 31.03.2027 + 10 = 10.04.2027 (суббота) -> 12.04.2027
    r = current_payments(1_000_000_000, 40_000_000, 'A', year=2027, quarter=1, received_year=2026)
    assert r == {'amount': 960_000_000, 'due': date(2027, 4, 12), 'report_year': 2026, 'report_quarter': 4}
    # ископаемые того же года: обычный срок 25.05.2027 (вторник)
    assert current_payments(1_000_000_000, 40_000_000, year=2027, quarter=1, received_year=2027)['due'] == date(2027, 5, 25)


def test_nonconforming_costs_r3_9_169():
    # ст. 818 п. 2 пп. 2): расходы 100 млн, из них 60 млн сверх «минимизации сопутствующих расходов»:
    # А 1 000 млн - 40 млн = 960 млн; Б 1 000 млн - 100 млн = 900 млн
    assert current_payments(1_000_000_000, 100_000_000, 'A', nonconforming_costs=60_000_000) == 960_000_000
    assert current_payments(1_000_000_000, 100_000_000, 'A', nonconforming_costs=60_000_000, reading_169='B') == 900_000_000
    assert current_payments(1_000_000_000, 100_000_000, 'A') == 900_000_000
    with pytest.raises(ValueError):
        current_payments(1, 1, reading_169='Б')
