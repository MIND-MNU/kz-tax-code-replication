"""Формы акцизов 400.00 и 400.02 против НК ст. 536-543 (В3-67; Н3.5-30, Н3.5-31; вне волны).

Н3.5-30. Закон: НК ст. 538 п. 2 (порча, утрата учётно-контрольных марок рассматриваются как реализация), ст. 543 п. 1 ч. 2 (акциз по
маркам исходя из ставок и объёма тары на марке), ст. 537 строка 9 (вино 38 тг за литр). Форма (файл форм 5208): 400.02.012 = сумма строк
400.02.002...400.02.010, строка 011 (марки) не входит; в 400.03.012 (файл форм 5235) марки входят (002...011).
Н3.5-31. Закон: ст. 537 строка 21, 100 тг за куб. см (ТС на 10 и более человек, двигатель более 3 000 куб. см, кроме микроавтобусов,
автобусов и троллейбусов, ст. 536 пп. 6)). Форма: строка 400.00.008 (файл форм 5116) берёт 400.08.011 по товарам пп. 6) ст. 536, строка
400.00.013 (5121) заполняется по тем же ТС; 400.00.014 (5122) = сумма 001...013."""
from decimal import Decimal

WINE_RATE = Decimal(38)      # НК ст. 537 строка 9, тг за литр
CC_RATE = Decimal(100)       # НК ст. 537 строка 21, тг за куб. см


def marks_base_litres(marks: int, tare_litres: Decimal) -> Decimal:
    """Строка 400.02.011, графа С: количество марок x ёмкость тары (файл форм 5207)."""
    return marks * tare_litres


def alcohol_tax_law(base_rows_002_010: Decimal, marks_base_011: Decimal, rate: Decimal) -> Decimal:
    """Закон: база = операции + порча и утрата марок (ст. 538 п. 2, ст. 543 п. 1 ч. 2)."""
    return (base_rows_002_010 + marks_base_011) * rate


def line_012_form(base_rows_002_010: Decimal, marks_base_011: Decimal) -> Decimal:
    """Форма 400.02.012: сумма строк 002...010, строка 011 не входит."""
    return base_rows_002_010


def alcohol_tax_form(base_rows_002_010: Decimal, marks_base_011: Decimal, rate: Decimal) -> Decimal:
    """400.02.014 по форме при 012 x 013 (формулы у 014 в пояснении нет, как у 400.03.014)."""
    return line_012_form(base_rows_002_010, marks_base_011) * rate


def line_012_tobacco_form(base_rows_002_010: Decimal, marks_base_011: Decimal) -> Decimal:
    """Форма 400.03.012: сумма строк 002...011, марки входят."""
    return base_rows_002_010 + marks_base_011


def vehicles_tax_law(vehicles: int, cc: int) -> Decimal:
    return CC_RATE * cc * vehicles


def vehicles_tax_form(vehicles: int, cc: int, fill_008: bool = True, fill_013: bool = True) -> Decimal:
    """Строки 400.00.008 и 400.00.013 при заполнении обеих (400.00.014 = сумма 001...013)."""
    one = vehicles_tax_law(vehicles, cc)
    return one * (int(fill_008) + int(fill_013))
