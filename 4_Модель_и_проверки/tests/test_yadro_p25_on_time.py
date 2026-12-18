"""Правки ядра, пачка p25: nk/nds/invoice.py::invoice_on_time (НК ст. 493, ст. 64 п. 2)."""
from datetime import date

import pytest

from nk.nds import invoice as I


# --- invoice_on_time ---
def test_on_time_perenos_64_p2_variant_b():
    # НК ст. 493 п. 1, ст. 64 п. 2 ч. 2 (Р2-4-21, вариант Б): 31.01.2026 + 15 = 15.02.2026 (вс) -> 16.02.2026 (пн)
    f = I.invoice_on_time
    assert f('regular', date(2026, 1, 31), date(2026, 2, 16), reading='B') is True
    assert f('regular', date(2026, 1, 31), date(2026, 2, 17), reading='B') is False
    # было: вариант А по умолчанию, 16.02 False; по норме вариант Б по умолчанию, перенос с 15.02 (вс) на 16.02 (ст. 64 п. 2)
    assert f('regular', date(2026, 1, 31), date(2026, 2, 16)) is True
    assert f('regular', date(2026, 1, 31), date(2026, 2, 16), reading='A') is False      # вариант А: без переноса
    # п. 7 ч. 2: 02.03.2026 + 180 = 29.08.2026 (сб) -> 31.08.2026 (пн)
    assert f('additional_successor', date(2026, 3, 2), date(2026, 8, 31), reading='B') is True
    assert f('additional_successor', date(2026, 3, 2), date(2026, 9, 1), reading='B') is False
    # п. 2 пп. 1): оборот 10.08.2026, 20.09.2026 (вс) -> 21.09.2026 (пн)
    assert f('energy_water_gas', date(2026, 8, 10), date(2026, 9, 21), reading='B') is True
    assert f('energy_water_gas', date(2026, 8, 10), date(2026, 9, 22), reading='B') is False
    with pytest.raises(ValueError):
        f('regular', date(2026, 1, 31), date(2026, 2, 16), reading='b')


def test_on_time_p7_umenshenie_15_dney():
    # НК ст. 493 п. 7: 180 дней только в сторону увеличения; уменьшение у правопреемника: 15 дней (04.03 + 15 = 19.03)
    f = I.invoice_on_time
    assert f('additional_successor', date(2026, 3, 4), date(2026, 6, 1)) is True
    assert f('additional_successor', date(2026, 3, 4), date(2026, 6, 1), direction='decrease') is False
    assert f('additional_successor', date(2026, 3, 4), date(2026, 3, 19), direction='decrease') is True
    with pytest.raises(ValueError):
        f('additional_successor', date(2026, 3, 4), date(2026, 3, 19), direction='down')


def test_on_time_sohranenie():
    d = date(2026, 3, 10)
    # было: 26.03 поздно; по норме 10.03 + 15 = 25.03.2026 нерабочий (перенос выходного 21-22.03 по закону о праздниках, nk/core/calendar.py),
    # срок 26.03, поздно 27.03 (ст. 64 п. 2)
    assert I.invoice_on_time('regular', d, date(2026, 3, 26)) and not I.invoice_on_time('regular', d, date(2026, 3, 27))
    assert I.invoice_on_time('media', d, date(2026, 1, 5))
    assert I.invoice_on_time('nonresident_purchase', date(2026, 3, 1), date(2026, 3, 22), payment_date=date(2026, 3, 20))
