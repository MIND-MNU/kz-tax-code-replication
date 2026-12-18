"""В3-12 (реестр переключателей docs/v3/perekljuchateli.csv): свойства развилок, которых не было в тестах.
Счёт дней угона: период угона = дни после даты регистрации заявления (stolen_doy) до возврата (returned_doy)
или до конца года; начисляется остальная часть года (как в примере docstring)."""
import pytest

from nk.transport.tax import stolen_year_share
from nk.kpn.fx_gain import fx_gain_tenge


def test_угон_развилка_Р2_3_пример_из_docstring_оба_варианта():
    """НК ст. 566 п. 6, развилка Р2-3: угон 15 марта (74-й день), возврат 10 августа (222-й):
    вариант А (целые месяцы, 7 из 12): 7/12; вариант Б (по дням): (365 - 148) / 365."""
    assert stolen_year_share(365, 74, 222, 'A', months=7) == pytest.approx(7 / 12)
    assert stolen_year_share(365, 74, 222, 'B') == pytest.approx(217 / 365)


def test_угон_вариант_А_без_месяцев_ошибка_и_неизвестный_вариант():
    """Вариант А требует число месяцев; неизвестное значение развилки отвергается."""
    with pytest.raises(ValueError):
        stolen_year_share(365, 74, 222, 'A')
    with pytest.raises(ValueError):
        stolen_year_share(365, 74, 222, 'C', months=7)


def test_угон_без_возврата_вариант_Б_до_конца_года():
    """Вариант Б без даты возврата: угон продолжается до конца года, начисляется 74 дня из 365 (до угона, по коду)."""
    assert stolen_year_share(365, 74, None, 'B') == pytest.approx(74 / 365)
    assert 0 <= stolen_year_share(365, 300, None, 'B') <= 1


def test_угон_вариант_Б_доля_в_пределах_года():
    """Вариант Б: доля года от 0 до 1 при любых днях регистрации и возврата (сетка дней, без выхода за год)."""
    for stolen in range(1, 366, 31):
        for back in (None, stolen, 365):
            v = stolen_year_share(365, stolen, back, 'B')
            assert 0 <= v <= 1, (stolen, back, v)


def test_курсовая_разница_варианты_равны_при_равных_курсах():
    """НК ст. 384-ст. курсовой разницы (развилка по дате курса): при одинаковом курсе на дату продажи и конец периода
    оба варианта дают одинаковый результат; при разных курсах sale_day берёт курс продажи, period_end курс конца периода."""
    assert fx_gain_tenge(1000.0, 480.0, 480.0) == fx_gain_tenge(1000.0, 480.0, 480.0, 'period_end') == 480000.0
    assert fx_gain_tenge(1000.0, 480.0, 470.0) == 480000.0
    assert fx_gain_tenge(1000.0, 480.0, 470.0, 'period_end') == 470000.0


def test_курсовая_разница_неизвестный_вариант_ошибка():
    with pytest.raises(ValueError):
        fx_gain_tenge(1000.0, 480.0, 470.0, 'average')


def test_срок_владения_календарный_и_по_дням_расходятся_на_високосном_дне():
    """НК ст. 382 п. 5 пп. 1), 3): «срок владения N лет и более с даты регистрации». Режим по умолчанию (calendar) считает
    годовщину календарно. Режим days считает 365 x N дней, поэтому на границе с 29 февраля високосного года даёт срок
    «1 год» на день раньше (расхождение зафиксировано; days не применяется по умолчанию)."""
    import datetime as dt
    from nk.ipn.property import held_at_least
    reg, sale = dt.date(2023, 3, 1), dt.date(2024, 2, 29)
    assert held_at_least(reg, sale, 1) is False
    assert held_at_least(reg, sale, 1, 'calendar') is False
    assert held_at_least(reg, sale, 1, 'days') is True
    assert held_at_least(reg, dt.date(2024, 3, 1), 1) is True
