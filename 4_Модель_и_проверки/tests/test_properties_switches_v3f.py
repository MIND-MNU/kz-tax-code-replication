"""В3-12 (исполнитель 7, запуск 08.12.2026, продолжение): тесты на развилки из docs/v3/perekljuchateli.csv,
которые по имени функции и переключателя не встречались в tests/ (переключатель передавался позиционно или
проверялся другими тестами; см. также test_properties_switches_v3e.py, test_gorizont.py, test_ndpi_hc.py).

- (reading_sn у nk/applied/selhoz/model.py::burden убран по В3-108: мёртвый параметр, развилки за ним нет.)
- nk/subsoil/ndpi_hc.py::ndpi_gas, own_needs_reading='B' (Р2-4-12): ставка 10% выше внутреннего рынка
  (0,5-1,5%), поэтому вариант Б не снижает налог; собственные нужды ограничены объёмом внутреннего рынка.
Значения норм не выбираются: тесты проверяют только свойства кода.
"""
import pytest

from nk.subsoil.ndpi_hc import GAS_RATE, gas_rate_domestic, ndpi_gas, split_volume, value_of_parts


# --- nk/subsoil/ndpi_hc.py::ndpi_gas, own_needs_reading ----------------------------------------

def _gas_values():
    p = split_volume(1000, gas_domestic_or_own=400, flare=100)
    return value_of_parts(p, 0, gas_domestic_avg_price=10, flare_max_wholesale_price=8)


def test_ndpi_gas_variant_b_ne_snizhaet_nalog():
    v = _gas_values()
    base = ndpi_gas(v, 0.5e9, 'A')
    assert GAS_RATE > gas_rate_domestic(0.5e9)          # 10% выше ставки внутреннего рынка
    for own in (0.0, 100.0, 400.0, 10_000.0):
        assert ndpi_gas(v, 0.5e9, 'B', own) >= base - 1e-6


def test_ndpi_gas_variant_b_monotonen_i_ogranichen():
    v = _gas_values()
    vals = [ndpi_gas(v, 0.5e9, 'B', own) for own in (0.0, 100.0, 200.0, 400.0)]
    assert vals == sorted(vals)                          # рост собственных нужд не снижает налог
    # собственные нужды ограничены величиной values['gas_domestic_or_own'] (4000): сверх неё эффекта нет
    cap = v['gas_domestic_or_own']
    assert ndpi_gas(v, 0.5e9, 'B', cap) == pytest.approx(ndpi_gas(v, 0.5e9, 'B', 10_000.0))
    assert ndpi_gas(v, 0.5e9, 'B', 400.0) < ndpi_gas(v, 0.5e9, 'B', cap)
    assert ndpi_gas(v, 0.5e9, 'B', 0.0) == pytest.approx(ndpi_gas(v, 0.5e9, 'A'))
