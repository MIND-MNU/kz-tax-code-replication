"""В3-12 (исполнитель 7, запуск 8 от 08.12.2026): свойства развилок, которых не было в docs/v3/svoystva.md по имени функции.

- nk/ipn/gains.py::ddu_assignment_exempt, mode (НК ст. 382 п. 6): срок три года от договора или от приобретения
  права уступкой. Свойства: монотонность по дате уступки (после освобождения освобождение не теряется); режим 'days'
  не строже режима 'calendar'; расхождение режимов только при 29 февраля внутри срока.
- nk/ipn/gains.py::housing_exempt_ddu, mode (НК ст. 382 п. 5 пп. 2)): два срока (два года с регистрации или три года с
  договора). Свойства: договор не отнимает освобождение, которое есть по регистрации; без договора условие сводится
  к сроку с регистрации; монотонность по дате продажи.
- nk/kpn/fx_gain.py::fx_gain_tenge, variant (sale_day / period_end): линейность по курсу, совпадение вариантов при равных
  курсах, знак результата, неизвестный вариант даёт ошибку.

Тесты проверяют только свойства кода. Какой срок и курс верны по норме, решает аудит (развилки Р3, docs/razvilki.md).
Числа норм здесь не задаются, кроме срока 3 и 2 лет из текста ст. 382 п. 5-6, который уже закодирован в функциях.
"""
import datetime as dt

import pytest
from hypothesis import given, settings, strategies as st, assume

from nk.ipn.gains import ddu_assignment_exempt, housing_exempt_ddu
from nk.ipn.property import held_at_least
from nk.kpn.fx_gain import fx_gain_tenge


D = dt.date
SETTINGS = settings(max_examples=300, deadline=None)

dates = st.dates(min_value=D(2000, 1, 1), max_value=D(2060, 12, 31))
optional_dates = st.one_of(st.none(), dates)


def _has_feb29(a: D, b: D) -> bool:
    """Есть ли 29 февраля в полуоткрытом интервале (a, b]."""
    return any(_is_leap(y) and a < D(y, 2, 29) <= b for y in range(a.year, b.year + 1))


def _is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


# --- ddu_assignment_exempt (ст. 382 п. 6), mode ---

@SETTINGS
@given(contract=dates, a1=dates, a2=dates, reg=optional_dates)
def test_уступка_дду_монотонна_по_дате_уступки(contract, a1, a2, reg):
    """НК ст. 382 п. 6: если три года прошли к дате уступки a1, то и к любой более поздней дате a2 они прошли.
    Проверяется в обоих режимах срока."""
    assume(a1 <= a2)
    for mode in ('calendar', 'days'):
        if ddu_assignment_exempt(contract, a1, reg, mode):
            assert ddu_assignment_exempt(contract, a2, reg, mode), (mode, contract, a1, a2, reg)


@SETTINGS
@given(contract=dates, assignment=dates, reg=optional_dates)
def test_уступка_дду_режим_дней_не_строже_календаря(contract, assignment, reg):
    """Режим 'days' считает 365 дней за год. Срок в днях 1095 не больше календарного срока (1095 или 1096 дней
    с 29 февраля), поэтому если календарный режим освобождает, то и режим дней освобождает."""
    if ddu_assignment_exempt(contract, assignment, reg, 'calendar'):
        assert ddu_assignment_exempt(contract, assignment, reg, 'days')


@SETTINGS
@given(contract=dates, assignment=dates, reg=optional_dates)
def test_уступка_дду_режимы_расходятся_только_при_29_февраля(contract, assignment, reg):
    """Если режимы дают разный ответ, то в срок владения попадает 29 февраля (иначе срок в днях и календарный совпадают)."""
    start = reg or contract
    cal = ddu_assignment_exempt(contract, assignment, reg, 'calendar')
    days = ddu_assignment_exempt(contract, assignment, reg, 'days')
    if cal != days:
        # трёхлетний срок в днях не длиннее 1096; расхождение возможно только если 29 февраля попадает в срок
        assert _has_feb29(start, start + dt.timedelta(days=1096)), (start, assignment)


def test_уступка_дду_пример_без_високосного_дня():
    """Договор 1 марта 2025, уступка 1 марта 2028: три года, 29 февраля нет, оба режима дают освобождение."""
    assert ddu_assignment_exempt(D(2025, 3, 1), D(2028, 3, 1), None, 'calendar') is True
    assert ddu_assignment_exempt(D(2025, 3, 1), D(2028, 3, 1), None, 'days') is True
    assert ddu_assignment_exempt(D(2025, 3, 1), D(2028, 2, 28), None, 'calendar') is False


# --- housing_exempt_ddu (ст. 382 п. 5 пп. 2)), mode ---

@SETTINGS
@given(reg=dates, contract=dates, sale=dates, mode=st.sampled_from(['calendar', 'days']))
def test_жильё_дду_договор_не_отнимает_освобождение_по_регистрации(reg, contract, sale, mode):
    """Добавление даты договора может только добавить освобождение, но не отнять его."""
    if housing_exempt_ddu(reg, None, sale, mode):
        assert housing_exempt_ddu(reg, contract, sale, mode)


@SETTINGS
@given(reg=optional_dates, sale=dates, mode=st.sampled_from(['calendar', 'days']))
def test_жильё_дду_без_договора_срок_только_с_регистрации(reg, sale, mode):
    """Без даты договора освобождение равно условию 'два года с регистрации' и не бывает без регистрации."""
    expected = reg is not None and held_at_least(reg, sale, 2, mode)
    assert housing_exempt_ddu(reg, None, sale, mode) is expected


@SETTINGS
@given(reg=optional_dates, contract=optional_dates, s1=dates, s2=dates, mode=st.sampled_from(['calendar', 'days']))
def test_жильё_дду_монотонно_по_дате_продажи(reg, contract, s1, s2, mode):
    """Освобождение, которое есть на дату продажи s1, сохраняется на любую более позднюю дату s2."""
    assume(s1 <= s2)
    if housing_exempt_ddu(reg, contract, s1, mode):
        assert housing_exempt_ddu(reg, contract, s2, mode)


def test_жильё_дду_пример_два_года_и_три_года():
    """Регистрация 1 мая 2024: два года с регистрации к 1 мая 2026. Договор 1 мая 2023: три года к 1 мая 2026."""
    assert housing_exempt_ddu(D(2024, 5, 1), None, D(2026, 4, 30)) is False
    assert housing_exempt_ddu(D(2024, 5, 1), None, D(2026, 5, 1)) is True
    assert housing_exempt_ddu(None, D(2023, 5, 1), D(2026, 4, 30)) is False
    assert housing_exempt_ddu(None, D(2023, 5, 1), D(2026, 5, 1)) is True


# --- fx_gain_tenge (variant) ---

@SETTINGS
@given(gain=st.floats(min_value=-1e9, max_value=1e9, allow_nan=False),
       r1=st.floats(min_value=1, max_value=1e4, allow_nan=False),
       r2=st.floats(min_value=1, max_value=1e4, allow_nan=False))
def test_курсовая_разница_линейна_и_знак_сохраняется(gain, r1, r2):
    """Результат в тенге: курсовая разница в валюте, умноженная на курс варианта. Знак результата совпадает со знаком
    разницы (курс положительный)."""
    for variant, rate in (('sale_day', r1), ('period_end', r2)):
        out = fx_gain_tenge(gain, r1, r2, variant)
        assert out == pytest.approx(gain * rate, rel=1e-12, abs=1e-6)
        if gain > 0:
            assert out > 0
        elif gain < 0:
            assert out < 0


@SETTINGS
@given(gain=st.floats(min_value=-1e9, max_value=1e9, allow_nan=False),
       rate=st.floats(min_value=1, max_value=1e4, allow_nan=False))
def test_курсовая_разница_варианты_совпадают_при_равных_курсах(gain, rate):
    """Если курс на день продажи равен курсу на конец периода, оба варианта дают один результат."""
    assert fx_gain_tenge(gain, rate, rate, 'sale_day') == fx_gain_tenge(gain, rate, rate, 'period_end')


def test_курсовая_разница_неизвестный_вариант_ошибка():
    with pytest.raises(ValueError):
        fx_gain_tenge(100.0, 470.0, 480.0, 'other')
