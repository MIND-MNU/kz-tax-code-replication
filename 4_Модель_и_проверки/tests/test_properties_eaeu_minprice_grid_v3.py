"""В3-12 (запуск 35, исполнитель 7): сетка свойств налога на импорт при минимальной цене (НК ст. 518 п. 2, развилка Р3.2-13).
Вариант А (ч. 7: разница по ставке 16%): суммарный налог не убывает с ценой и без обрыва на минимальной цене.
Вариант Б (ч. 8 по букве: разница без ставки): ниже минимальной цены налог УБЫВАЕТ с ростом заявленной цены (штраф за занижение);
это свойство варианта Б, закреплённое как есть, а не как ошибка: выбор варианта остаётся развилкой."""
import pytest

from nk.eaeu.vat import import_base, RATE_STD

MIN_PRICE = 1000.0
GRID = [float(p) for p in range(0, 2001, 50)]


def total_tax(price, reading):
    r = import_base(price, minimum_price_value=MIN_PRICE, gap_reading=reading)
    return r['base'] * RATE_STD + r['extra_tax_on_min_price_gap']


def test_reading_a_nondecreasing_and_no_break_at_minimum():
    taxes = [total_tax(p, 'A') for p in GRID]
    assert all(b >= a - 1e-9 for a, b in zip(taxes, taxes[1:]))
    assert total_tax(MIN_PRICE - 0.01, 'A') == pytest.approx(total_tax(MIN_PRICE, 'A'), abs=0.01)  # 160 тг на обеих сторонах
    assert total_tax(0.0, 'A') == pytest.approx(MIN_PRICE * RATE_STD)                           # ниже минимума налог = 16% от минимума


def test_reading_b_falls_below_minimum_by_design_and_meets_a_at_minimum():
    below = [total_tax(p, 'B') for p in GRID if p < MIN_PRICE]
    assert all(b < a for a, b in zip(below, below[1:]))           # убывает: штраф за занижение
    assert total_tax(0.0, 'B') == MIN_PRICE                       # заявленная цена 0: налог 1 000 тг (100% разницы)
    assert total_tax(MIN_PRICE, 'B') == pytest.approx(total_tax(MIN_PRICE, 'A'))  # при минимуме варианты совпадают
    above = [total_tax(p, 'B') for p in GRID if p >= MIN_PRICE]
    assert all(b >= a - 1e-9 for a, b in zip(above, above[1:]))
