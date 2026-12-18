"""Форма 590.03 (НДПИ на подземные воды) против НК ст. 786 п. 2 (В3-71; Н3.5-29).

Закон: ставки в таблице п. 2 даны в МРП за 1 куб. м (строка 1: 0,003; 2: 0,001; 3: 0,250; 4: 0,005; 5: 1,000), МРП 2026 4 325 тг (sources/budget2026_rus.txt ст. 7 пп. 4));
округления ставки нет. Форма (файл форм 7735-7747, строки 590.03.003, 006, 009, 012, 015): «Данная ставка округляется до двух знаков после запятой»."""
from decimal import Decimal, ROUND_HALF_UP

MRP = Decimal(4325)
ROWS_MRP = {1: Decimal('0.003'), 2: Decimal('0.001'), 3: Decimal('0.250'), 4: Decimal('0.005'), 5: Decimal('1.000')}


def rate_law(row: int) -> Decimal:
    return ROWS_MRP[row] * MRP


def rate_form(row: int) -> Decimal:
    return rate_law(row).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def tax_law(row: int, volume_m3: int) -> Decimal:
    return rate_law(row) * volume_m3


def tax_form(row: int, volume_m3: int) -> Decimal:
    return rate_form(row) * volume_m3
