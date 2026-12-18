"""Правки ядра, пачка p25: nk/nds/invoice.py::paper_entry_deadline (НК ст. 492 п. 1, ст. 64 п. 2)."""
from datetime import date

import pytest

import nk.core.calendar
from nk.nds import invoice as I


# --- paper_entry_deadline ---
def test_paper_reading_vne_perechnya_i_bez_kalendarya():
    # НК ст. 492 п. 1, ст. 64 п. 2 (Р2-4-21): 07.02.2026 + 15 = 22.02.2026 (вс); вариант Б: 23.02.2026
    f = I.paper_entry_deadline
    assert f('technical_errors', date(2026, 2, 7), nk.core.calendar.is_workday, 'B') == date(2026, 2, 23)
    assert f('technical_errors', date(2026, 2, 7), None, 'B') == date(2026, 2, 23)      # календарь ядра по умолчанию
    assert f('technical_errors', date(2026, 2, 7), None, 'A') == date(2026, 2, 22)
    with pytest.raises(ValueError):
        f('technical_errors', date(2026, 2, 7), nk.core.calendar.is_workday, 'C')
