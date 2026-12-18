"""В3-12 (исполнитель 7, запуск 08.12.2026, Т-7, второй проход): свойства кода на развилки, которых не было
в docs/v3/svoystva.md по имени функции.

- nk/property/individual.py::shared_object_tax, reading (Р2-12): пример из докстринга (30 000 000, две доли по 1/2).
- nk/property/individual.py::tax_with_exemption, reading A/B/C (Р2-14): пример из докстринга (ветеран, 30 000 000),
  неотрицательность, верхняя граница налога, постоянный выигрыш варианта C при стоимости не ниже предела.
- nk/transport/tax.py::stolen_year_share, reading A/B (Р2-3): пример из докстринга (угон 74-й день, возврат 222-й).
- nk/transport/tax.py::annual_tax, coef_on_surcharge (Р2-2): разница вариантов равна надбавке, умноженной на (c - 1).

Тесты проверяют только свойства кода. Значения норм не выбираются: какой вариант верен, решает аудит.
"""
import pytest

from nk.property.individual import progressive_tax, shared_object_tax, tax_with_exemption
from nk.transport.tax import Vehicle, annual_tax, car_age_coef, service_years, stolen_year_share, surcharge

MRP = 4325


# --- nk/property/individual.py::shared_object_tax, Р2-12 -------------------------------------

def test_shared_single_owner_equals_scale_tax():
    """Одна доля 1.0: вариант А совпадает с налогом по шкале со всей стоимости."""
    for value in (1_000_000, 30_000_000, 80_000_000):
        assert shared_object_tax(value, [1.0], 'A') == [progressive_tax(value)]


def test_shared_example_from_docstring():
    """Пример докстринга: квартира 30 000 000, две доли по 1/2: А 26 100 каждому, Б 48 300 каждому."""
    assert shared_object_tax(30_000_000, [0.5, 0.5], 'A') == [26_100.0, 26_100.0]
    assert shared_object_tax(30_000_000, [0.5, 0.5], 'B') == [48_300.0, 48_300.0]


@pytest.mark.parametrize('value', [2_000_000, 15_000_000, 45_000_000])
def test_shared_variant_b_splits_total_proportionally(value):
    """Вариант Б: доли делят один и тот же налог со всей стоимости; сумма долей равна налогу (с точностью до копеек)."""
    shares = [0.2, 0.3, 0.5]
    parts = shared_object_tax(value, shares, 'B')
    assert sum(parts) == pytest.approx(progressive_tax(value), abs=0.02)
    assert parts[0] / parts[2] == pytest.approx(0.2 / 0.5, rel=1e-9)


@pytest.mark.parametrize('reading', ['A', 'B'])
def test_shared_rejects_bad_shares(reading):
    """Доли должны давать в сумме 1, иначе функция отказывает (ошибка, а не молчаливый результат)."""
    with pytest.raises(ValueError):
        shared_object_tax(30_000_000, [0.5, 0.4], reading)


def test_shared_variant_a_fragmentation_lowers_tax():
    """Стимул к дроблению (Н2-Б2-47): при варианте А два равных собственника платят меньше, чем один (пример докстринга)."""
    one = shared_object_tax(30_000_000, [1.0], 'A')[0]
    two_total = sum(shared_object_tax(30_000_000, [0.5, 0.5], 'A'))
    assert two_total < one


# --- nk/property/individual.py::tax_with_exemption, Р2-14 ------------------------------------

def test_exemption_example_from_docstring():
    """Пример докстринга: ветеран, квартира 30 000 000, предел 1 500 МРП = 6 487 500: А 64 162,50; Б 75 710,25."""
    assert tax_with_exemption([30_000_000], 'veteran', MRP, reading='A') == pytest.approx(64_162.5, abs=0.01)
    assert tax_with_exemption([30_000_000], 'veteran', MRP, reading='B') == pytest.approx(75_710.25, abs=0.01)


@pytest.mark.parametrize('reading', ['A', 'B', 'C'])
@pytest.mark.parametrize('value', [1_000_000, 6_487_500, 30_000_000])
def test_exemption_tax_between_zero_and_full(reading, value):
    """Налог с учётом предела неотрицателен и не больше налога без предела."""
    t = tax_with_exemption([value], 'veteran', MRP, reading=reading)
    assert 0 <= t <= progressive_tax(value) + 0.01


@pytest.mark.parametrize('reading', ['A', 'C'])
def test_exemption_tax_nondecreasing_in_value(reading):
    """Вариант А и С: налог не убывает с ростом стоимости одного объекта (сетка 0-50 млн, шаг 0,5 млн)."""
    prev = -1.0
    for k in range(0, 101):
        t = tax_with_exemption([k * 500_000], 'veteran', MRP, reading=reading)
        assert t >= prev - 0.01
        prev = t


def test_exemption_variant_c_gain_is_constant_above_limit():
    """Вариант С (Е3-11 п. 2): выигрыш налог(V) - налог(V минус предел) постоянен при V не ниже предела."""
    limit = 1500 * MRP
    gains = []
    for v in (limit, limit + 1_000_000, 2 * limit, 3 * limit):
        full = progressive_tax(v)
        with_ex = tax_with_exemption([v], 'veteran', MRP, reading='C')
        gains.append(round(full - with_ex, 2))
    assert all(g == pytest.approx(gains[0], abs=0.02) for g in gains)


def test_exemption_rejects_unknown_reading():
    with pytest.raises(ValueError):
        tax_with_exemption([30_000_000], 'veteran', MRP, reading='D')


# --- nk/transport/tax.py::stolen_year_share, Р2-3 --------------------------------------------

def test_stolen_variant_a_months():
    """Вариант А: доля года считается целыми месяцами (months / 12)."""
    assert stolen_year_share(365, 74, 222, 'A', months=7) == pytest.approx(7 / 12)


def test_stolen_variant_a_needs_months():
    with pytest.raises(ValueError):
        stolen_year_share(365, 74, 222, 'A')


def test_stolen_variant_b_example_from_docstring():
    """Пример докстринга: угон 15 марта (74-й день), возврат 10 августа (222-й): Б (365 - 148) / 365."""
    assert stolen_year_share(365, 74, 222, 'B') == pytest.approx(217 / 365)


def test_stolen_variant_b_no_return_charges_days_before_theft():
    """Без возврата: начислено только до угона, 74 дня из 365 (код: year_days - (year_days - stolen_doy))."""
    assert stolen_year_share(365, 74, None, 'B') == pytest.approx(74 / 365)


def test_stolen_variant_b_no_date_is_full_year():
    """Нет даты угона: налог за весь год (доля 1.0)."""
    assert stolen_year_share(365, None, None, 'B') == 1.0


@pytest.mark.parametrize('returned', [100, 150, 200, 250, 300, 364])
def test_stolen_variant_b_later_return_charges_less(returned):
    """Вариант Б: период угона от заявления до возврата не начисляется, поэтому чем позже возврат, тем меньше доля
    (не возрастает по дате возврата); доля в [0, 1]."""
    share = stolen_year_share(365, 74, returned, 'B')
    assert 0.0 <= share <= 1.0
    later = stolen_year_share(365, 74, returned + 1, 'B')
    assert later <= share + 1e-12


def test_stolen_rejects_unknown_reading():
    with pytest.raises(ValueError):
        stolen_year_share(365, 74, 222, 'C', months=7)


# --- nk/transport/tax.py::annual_tax, coef_on_surcharge (Р2-2) ---------------------------------

CARS = [
    Vehicle(kind='car', engine_cc=2000, year_made=2026),
    Vehicle(kind='car', engine_cc=3000, year_made=2018),
    Vehicle(kind='car', engine_cc=4500, year_made=2010),
    Vehicle(kind='car', engine_cc=1200, year_made=1995),
]


@pytest.mark.parametrize('v', CARS)
def test_coef_variants_differ_by_surcharge_times_coef_minus_one(v):
    """Р2-2: разница вариантов = надбавка x (c - 1), где c - возрастной коэффициент. Округление до копеек."""
    add = surcharge(v)
    c = car_age_coef(service_years(v, 2026))
    diff = annual_tax(v, 2026, MRP, coef_on_surcharge=True) - annual_tax(v, 2026, MRP, coef_on_surcharge=False)
    assert diff == pytest.approx(add * (c - 1), abs=0.02)


@pytest.mark.parametrize('v', CARS)
def test_coef_variants_equal_when_coef_is_one(v):
    """Если возрастной коэффициент равен 1, варианты совпадают."""
    if car_age_coef(service_years(v, 2026)) == 1:
        assert annual_tax(v, 2026, MRP, True) == annual_tax(v, 2026, MRP, False)
