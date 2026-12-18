"""В3-12 (исполнитель 7, запуск 8 от 08.12.2026, пятый блок): свойства развилок, которых не было в docs/v3/svoystva.md
по имени функции.

- nk/kpn/gains.py::disposal_result, reading A/B (Р-16, ст. 252 п. 2 пп. 3)): при реорганизации долговых бумаг вариант А
  учитывает только положительную разницу (убыток 0), вариант Б со знаком. Свойства: вне реорганизации прочтение не
  влияет; вариант А не меньше варианта Б и не отрицателен; вариант А = max(Б, 0).
- nk/kpn/fixed_assets.py::initial_cost_trust_return, reading A/B (Р-23, ст. 277 п. 12 пп. 2)): актив из доверительного
  управления, стоимость минус амортизация. Свойства: вариант А = max(Б, 0); вариант Б убывает по числу периодов;
  при норме x периоды не превышают 1 результат совпадает с вариантом Б и неотрицателен.

Тесты проверяют только свойства кода. Какое прочтение верно по норме, решает аудит (Р-16, Р-23).
"""
import pytest
from hypothesis import given, settings, strategies as st, assume

from nk.kpn.gains import disposal_result
from nk.kpn.fixed_assets import initial_cost_trust_return


SETTINGS = settings(max_examples=300, deadline=None)
money = st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)
signed = st.floats(min_value=-1e9, max_value=1e9, allow_nan=False, allow_infinity=False)


@SETTINGS
@given(value=signed, cost=signed)
def test_выбытие_вне_реорганизации_прочтение_не_влияет(value, cost):
    a = disposal_result('debt_security', value, cost, False, 'A')
    b = disposal_result('debt_security', value, cost, False, 'B')
    assert a == b == pytest.approx(value - cost, abs=1e-6)


@SETTINGS
@given(value=signed, cost=signed)
def test_выбытие_реорганизация_вариант_а_равен_максимуму_из_нуля_и_б(value, cost):
    """Р-16: при реорганизации вариант А = max(разница, 0), вариант Б = разница со знаком."""
    a = disposal_result('debt_security', value, cost, True, 'A')
    b = disposal_result('debt_security', value, cost, True, 'B')
    assert a >= 0.0
    assert a == pytest.approx(max(b, 0.0), abs=1e-6)
    assert a >= b - 1e-6


@SETTINGS
@given(value=money, norm=st.floats(min_value=0, max_value=1, allow_nan=False), periods=st.integers(0, 20))
def test_доверительное_управление_вариант_а_равен_максимуму_из_нуля_и_б(value, norm, periods):
    a = initial_cost_trust_return(value, norm, periods, 'A')
    b = initial_cost_trust_return(value, norm, periods, 'B')
    assert a >= 0.0
    assert a == pytest.approx(max(b, 0.0), abs=1e-6)


@SETTINGS
@given(value=money, norm=st.floats(min_value=0, max_value=1, allow_nan=False), p1=st.integers(0, 20), p2=st.integers(0, 20))
def test_доверительное_управление_вариант_б_убывает_по_периодам(value, norm, p1, p2):
    """Вариант Б: чем больше периодов в доверительном управлении, тем меньше остаточная стоимость (норма не отрицательна)."""
    assume(p1 <= p2)
    assert initial_cost_trust_return(value, norm, p2, 'B') <= initial_cost_trust_return(value, norm, p1, 'B') + 1e-6


@SETTINGS
@given(value=money, norm=st.floats(min_value=0, max_value=1, allow_nan=False), periods=st.integers(0, 20))
def test_доверительное_управление_без_обрыва_варианты_совпадают(value, norm, periods):
    """Если норма x периоды не больше 1, вариант А и вариант Б совпадают и не отрицательны."""
    assume(norm * periods <= 1.0)
    a = initial_cost_trust_return(value, norm, periods, 'A')
    b = initial_cost_trust_return(value, norm, periods, 'B')
    assert a == pytest.approx(b, abs=1e-6)
    assert b >= -1e-6
