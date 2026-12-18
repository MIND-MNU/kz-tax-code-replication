"""В3-12 (реестр переключателей docs/v3/perekljuchateli.csv, запуск 37 исполнителя 7): свойства развилок, которых
не было в тестах: календарь ст. 5 ч. 3 (reading 'one' / 'two'), ставка на нефть с 2027 года (mode ceil / floor / interp),
ставка на нефть в ndpi_oil (mode не действует до 2027 года), дата ввоза по виду транспорта (mode, входная дата сохраняется).
Свойства проверяются на сетках, а не на одном примере: каждое прочтение должно быть согласовано с остальными."""
import datetime as dt

import pytest

from nk.core.calendar import non_working_days, is_workday, next_workday
from nk.subsoil.ndpi_hc import oil_rate_2027, ndpi_oil, OIL_CATEGORIES, PRICES
from nk.eaeu.vat import import_date_by_transport


D = dt.date


# --- календарь: reading 'one' (один перенос на блок подряд идущих праздников) и 'two' (каждое совпадение даёт свой выходной)

@pytest.mark.parametrize('year', [2026, 2027, 2028, 2029, 2030])
def test_календарь_один_перенос_не_больше_двух(year):
    """НК ст. 5 ч. 3 (Закон о праздниках ст. 5 ч. 3): прочтение 'one' даёт набор нерабочих дней, вложенный в 'two'
    (каждый перенос 'one' есть и в 'two'); 'two' не меньше 'one' по числу дней. Число дней по годам не сравнивается с цифрами отчёта."""
    one = non_working_days(year, 'one')
    two = non_working_days(year, 'two')
    assert one <= two
    assert len(two) >= len(one)


def test_календарь_2026_прочтения_расходятся_на_24_и_25_марта():
    """Развилка из docstring nk/core/calendar.py: 21-22 марта 2026 выходные, 23 праздник. 'two': нерабочими становятся
    24 и 25 марта; 'one': только 24 марта. Совпадает ли это с текстом ст. 5 ч. 3, в sources не разрешено (развилка)."""
    one = non_working_days(2026, 'one')
    two = non_working_days(2026, 'two')
    assert D(2026, 3, 24) in one and D(2026, 3, 24) in two
    assert D(2026, 3, 25) not in one
    assert D(2026, 3, 25) in two


@pytest.mark.parametrize('reading', ['one', 'two'])
def test_календарь_следующий_рабочий_день_не_раньше_даты_и_рабочий(reading):
    """Свойство для обоих прочтений: next_workday(d) ≥ d, рабочий день, и между d и результатом нет рабочих дней."""
    d = D(2026, 3, 19)
    for _ in range(40):
        nw = next_workday(d, reading)
        assert nw >= d
        assert is_workday(nw, reading)
        x = d
        while x < nw:
            assert not is_workday(x, reading)
            x += dt.timedelta(days=1)
        d = d + dt.timedelta(days=3)


def test_календарь_неизвестное_прочтение_ошибка():
    with pytest.raises(ValueError):
        non_working_days(2026, 'three')


# --- ставка на нефть с 2027 года: цена между столбцами таблицы (Р2-4-11): ceil / floor / interp

GRID_TONNES = [100_000.0, 300_000.0, 800_000.0, 1_500_000.0, 6_000_000.0, 12_000_000.0]
GRID_PRICES = [5.0, 20.0, 37.5, 55.0, 71.3, 99.9, 130.0, 200.0, 260.0]


@pytest.mark.parametrize('tonnes', GRID_TONNES)
@pytest.mark.parametrize('price', GRID_PRICES)
def test_нефть_2027_interp_между_ceil_и_floor(tonnes, price):
    """Линейная интерполяция лежит между двумя соседними столбцами таблицы, которые выбирают ceil и floor:
    min(floor, ceil) ≤ interp ≤ max(floor, ceil). Все три значения - доли ставки (0..1)."""
    c = oil_rate_2027(tonnes, price, 'ceil')
    f = oil_rate_2027(tonnes, price, 'floor')
    i = oil_rate_2027(tonnes, price, 'interp')
    assert min(c, f) - 1e-12 <= i <= max(c, f) + 1e-12
    assert 0.0 <= i <= 1.0


@pytest.mark.parametrize('tonnes', GRID_TONNES)
def test_нефть_2027_на_точной_цене_столбца_все_прочтения_равны(tonnes):
    """Если цена совпадает со столбцом таблицы, ceil, floor и interp дают один и тот же столбец."""
    for p in PRICES:
        vals = {m: oil_rate_2027(tonnes, p, m) for m in ('ceil', 'floor', 'interp')}
        assert vals['ceil'] == vals['floor'] == vals['interp']


@pytest.mark.parametrize('tonnes', GRID_TONNES)
def test_нефть_2027_за_пределами_таблицы_цена_зажата(tonnes):
    """Цена ниже первого столбца считается первым столбцом, выше последнего - последним (для всех прочтений)."""
    lo, hi = PRICES[0], PRICES[-1]
    for m in ('ceil', 'floor', 'interp'):
        assert oil_rate_2027(tonnes, 0.0, m) == oil_rate_2027(tonnes, lo, m)
        assert oil_rate_2027(tonnes, 10_000.0, m) == oil_rate_2027(tonnes, hi, m)


def test_нефть_2027_неизвестный_режим_ведёт_себя_как_ceil():
    """В функции режим, не равный 'interp' и 'floor', идёт по ветке ceil (поведение по умолчанию): проверка, что
    опечатка в режиме не даёт тихо другой результат, чем ceil."""
    for p in GRID_PRICES:
        assert oil_rate_2027(1_500_000.0, p, 'ceil') == oil_rate_2027(1_500_000.0, p, 'ceilling')


# --- ndpi_oil: режим цены действует только с 2027 года; до 2027 года режим не меняет налог

def _values(commodity=100.0):
    v = {'commodity': commodity}
    for k in OIL_CATEGORIES:
        v[k] = 10.0
    return v


@pytest.mark.parametrize('tonnes', GRID_TONNES)
def test_нефть_2026_режим_цены_не_действует(tonnes):
    """НК ст. 778 п. 1 пп. 1): до 2027 года ставка по годовой добыче, цена не входит. Три режима дают одинаковый налог."""
    results = {m: ndpi_oil(_values(), tonnes, 2026, 150.0, 1.0, m) for m in ('ceil', 'floor', 'interp')}
    assert results['ceil'] == results['floor'] == results['interp']


@pytest.mark.parametrize('tonnes', GRID_TONNES)
def test_нефть_2027_налог_между_прочтениями_режима(tonnes):
    """С 2027 года налог = (товарные + коэффициент x внутренние) x ставка: при том же объёме и цене налог по interp
    лежит между налогами по floor и ceil (ставка монотонна между соседними столбцами)."""
    v = _values()
    tax = {m: ndpi_oil(v, tonnes, 2027, 71.3, 0.5, m) for m in ('ceil', 'floor', 'interp')}
    assert min(tax['ceil'], tax['floor']) - 1e-9 <= tax['interp'] <= max(tax['ceil'], tax['floor']) + 1e-9


# --- дата ввоза по виду транспорта: входная дата сохраняется; неизвестный вид - ошибка

@pytest.mark.parametrize('mode', ['air_sea', 'road', 'rail', 'pipeline_line', 'post'])
def test_дата_ввоза_по_виду_транспорта_входная_дата(mode):
    """НК ст. 516 п. 2 часть пятая: дата ввоза = дата события вида транспорта; в функции событие подаётся на вход,
    поэтому результат равен входу для каждого вида."""
    d = D(2026, 5, 17)
    assert import_date_by_transport(mode, d) == d


def test_дата_ввоза_неизвестный_вид_ошибка():
    with pytest.raises(ValueError):
        import_date_by_transport('ship', D(2026, 5, 17))
