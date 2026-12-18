"""В3-12 (исполнитель 7, запуск 8 от 08.12.2026, третий блок): свойства развилок, которых не было в docs/v3/svoystva.md
по имени функции, nk/kpn/reduction_337.py.

- disabled_workers_reduction, variant A/B (Р3.2-6, НК ст. 337 п. 1 пп. 3)): вариант А даёт 2 x расходов на труд лиц
  с инвалидностью, вариант Б даёт 1 x (2-кратный размер включает обычный вычет). Свойства: разница вариантов равна
  расходам на труд; оба линейны по расходам; неизвестный вариант даёт ошибку.
- exempt_income_reduction, пп. 9), 10), 15) (сроки ст. 848 п. 2): уменьшение есть либо полная сумма, либо 0; после срока
  не возвращается (нерастущая функция года).
- exempt_income_reduction, пп. 13) (развилка Р-18, reading A/B): результат только 0 или сумма; неизвестный пункт даёт KeyError.

Тесты проверяют только свойства кода. Срок и вариант по норме решает аудит (docs/razvilki.md, Р3.2-6, Р-18).
"""
import pytest
from hypothesis import given, settings, strategies as st, assume

from nk.kpn.reduction_337 import disabled_workers_reduction, exempt_income_reduction


SETTINGS = settings(max_examples=300, deadline=None)
money = st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)


@SETTINGS
@given(wages=money, sn=money)
def test_труд_инвалидов_разница_вариантов_равна_расходам(wages, sn):
    """Вариант А = 2 x расходы + 50% СН; вариант Б = 1 x расходы + 50% СН. Разница равна расходам на труд."""
    a = disabled_workers_reduction(wages, sn, 'A')
    b = disabled_workers_reduction(wages, sn, 'B')
    assert a - b == pytest.approx(wages, rel=1e-9, abs=1e-6)


@SETTINGS
@given(wages=money, sn=money, variant=st.sampled_from(['A', 'B']))
def test_труд_инвалидов_линейность_и_неотрицательность(wages, sn, variant):
    out = disabled_workers_reduction(wages, sn, variant)
    assert out >= 0.0
    assert disabled_workers_reduction(2 * wages, 2 * sn, variant) == pytest.approx(2 * out, rel=1e-9, abs=1e-6)


def test_труд_инвалидов_пример_из_докстринга_и_ошибка():
    """Пример из докстринга: расходы 1 000, СН 100: А 2 050, Б 1 050."""
    assert disabled_workers_reduction(1000.0, 100.0, 'A') == pytest.approx(2050.0)
    assert disabled_workers_reduction(1000.0, 100.0, 'B') == pytest.approx(1050.0)
    with pytest.raises(ValueError):
        disabled_workers_reduction(1000.0, 100.0, 'C')


@SETTINGS
@given(sub=st.sampled_from([9, 10, 15]), amount=money, y1=st.integers(2026, 2040), y2=st.integers(2026, 2040))
def test_освобождение_доход_срок_не_возвращается(sub, amount, y1, y2):
    """Пункты 9), 10), 15) действуют до срока (ст. 848 п. 2): сумма есть в годах до срока, после срока 0. Функция
    по году не растёт."""
    assume(y1 <= y2)
    out1 = exempt_income_reduction(sub, amount, y1)
    out2 = exempt_income_reduction(sub, amount, y2)
    assert out1 in (0.0, amount)
    assert out2 in (0.0, amount)
    assert out2 <= out1 + 1e-9


@SETTINGS
@given(amount=money, year=st.integers(2026, 2040), reading=st.sampled_from(['A', 'B']))
def test_вознаграждение_устойчивости_результат_ноль_или_сумма(amount, year, reading):
    """Пункт 13) (Р-18): уменьшение либо полная сумма, либо 0, при обоих прочтениях."""
    out = exempt_income_reduction(13, amount, year, reading)
    assert out in (0.0, amount)


def test_освобождение_неизвестный_пункт_ошибка():
    with pytest.raises(KeyError):
        exempt_income_reduction(99, 100.0, 2026)
