"""В3-12 (замечание аудитора 3, запуск 3): детерминированная сетка монотонности налога на транспорт.
Гипотеза-тест (test_properties_v3_wave2.py) проверяет случайные объёмы; здесь полная сетка 0-8000 куб. см, шаг 50."""
import pytest

from nk.transport.tax import Vehicle, annual_tax


@pytest.mark.parametrize('year_made', [2026, 2010, 1990])
@pytest.mark.parametrize('coef_on_surcharge', [True, False])
def test_налог_на_легковые_не_убывает_с_объёмом_двигателя(year_made, coef_on_surcharge):
    """НК ст. 565, 566 п. 1: годовая сумма налога на легковой автомобиль не отрицательна и не убывает с объёмом двигателя
    (0-8000 куб. см, шаг 50) при годе выпуска 2026, 2010 и 1990; развилка Р2-2 (coef_on_surcharge) проверена в обоих вариантах."""
    prev = None
    for cc in range(0, 8001, 50):
        t = annual_tax(Vehicle('car', engine_cc=cc, year_made=year_made), coef_on_surcharge=coef_on_surcharge)
        assert t >= 0, (cc, t)
        if prev is not None:
            assert t >= prev, (cc, prev, t)
        prev = t
