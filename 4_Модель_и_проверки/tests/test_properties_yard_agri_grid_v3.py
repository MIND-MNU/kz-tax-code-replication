"""В3-12 (запуск 35, исполнитель 7): детерминированные сетки для придомовых и сельхоз-участков физлиц (НК ст. 602 п. 3, 4).
Гипотезы-тесты по этим функциям в каталоге не было; здесь полная сетка, шаг по площади."""
import pytest

from nk.property.individual import yard_plot_tax, agri_lph_plot_tax


@pytest.mark.parametrize('big_city', [True, False])
@pytest.mark.parametrize('reduced_above', [False, True])
def test_yard_plot_nonneg_monotone_in_area(big_city, reduced_above):
    """НК ст. 602 п. 3: налог на придомовой участок неотрицателен и не убывает с площадью (0-20 000 кв. м, шаг 10),
    оба варианта местного снижения ставки свыше лимита (reduced_above)."""
    prev = -1.0
    for a in range(0, 20_001, 10):
        t = yard_plot_tax(a, big_city, reduced_above)
        assert t >= 0 and t >= prev, (a, prev, t)
        prev = t


@pytest.mark.parametrize('big_city', [True, False])
def test_yard_plot_continuous_at_limit(big_city):
    """Обрыва у порога лимита площади нет: до и после лимита налог меняется на площадь x ставка (0,20 или базовая)."""
    lim = 1000 if big_city else 5000
    for a in (lim - 0.01, lim, lim + 0.01):
        assert abs(yard_plot_tax(a, big_city) - yard_plot_tax(lim, big_city)) <= 0.02 + 6.0 * abs(a - lim)


def test_agri_lph_plot_nonneg_monotone_and_step_at_half_hectare():
    """НК ст. 602 п. 4: 20 тг за 0,01 га до 0,50 га включительно, далее 100 тг за 0,01 га; сетка 0-2 га, шаг 0,001 га."""
    prev = -1.0
    for k in range(0, 2001):
        t = agri_lph_plot_tax(k / 1000)
        assert t >= 0 and t >= prev, (k, prev, t)
        prev = t
    assert agri_lph_plot_tax(0.5) == 1000.0          # 50 единиц по 0,01 га x 20 тг
    assert agri_lph_plot_tax(0.51) == round(1000.0 + 100.0, 2)   # 1 единица свыше порога 100 тг
