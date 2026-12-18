"""С-1, строка таблицы B № 91 (Е4-14): развилка Р3.9-91, НК ст. 415 п. 2 пп. 1), п. 3: «до дня снятия с регистрационного учета»."""
from datetime import date

import pytest

from nk.core.tri import UNKNOWN
from nk.ipn.self_declared import tax_period, tax_period_3vl

Y0 = date(2026, 1, 1)


def test_p391_day_of_deregistration():
    reg, dereg = date(2026, 4, 10), date(2026, 8, 1)
    a = tax_period(Y0, reg, dereg)
    b = tax_period(Y0, reg, dereg, reading_91='B')
    assert a == (reg, date(2026, 8, 1)) and (a[1] - a[0]).days + 1 == 114
    assert b == (reg, date(2026, 7, 31)) and (b[1] - b[0]).days + 1 == 113
    assert tax_period(Y0, deregistered=date(2026, 12, 31), reading_91='B') == (Y0, date(2026, 12, 30))
    assert tax_period(Y0, deregistered=date(2026, 12, 31)) == (Y0, date(2026, 12, 31))
    assert tax_period(Y0, deregistered=date(2027, 2, 1), reading_91='B') == (Y0, date(2026, 12, 31))
    assert tax_period(Y0) == tax_period(Y0, reading_91='B') == (Y0, date(2026, 12, 31))
    assert tax_period_3vl(Y0, reg, dereg, reading_91='B') == b
    assert tax_period_3vl(Y0, reg, UNKNOWN, reading_91='B') == (reg, UNKNOWN)
    with pytest.raises(ValueError):
        tax_period(Y0, deregistered=dereg, reading_91='C')
