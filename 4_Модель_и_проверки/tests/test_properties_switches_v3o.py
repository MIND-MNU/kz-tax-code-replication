"""В3-12 (исполнитель 7, 08.12.2026, Haiku-запуск): свойства двух развилок, которых не было в тестах по имени:
отчётность резидента при добровольной уплате за нерезидента (nonres/withholding.resident_voluntary_report_deadline,
Р2-3-9: квартал получения сведений налоговым органом А или резидентом Б) и малые контракты до 2009 года
(subsoil/historic.schedule, Р2-4-22, small_old_reading A/B). Проверяются соотношения между прочтениями и пример
из докстринга; нормы и даты не подтверждаются здесь, развилки открыты (docs/razvilki.md)."""
import datetime as dt
import math

import pytest

from nk.nonres.withholding import resident_voluntary_report_deadline
from nk.subsoil.historic import LUMP_LIMIT_MRP, MAX_YEARS, MIN_INSTALLMENT_MRP, schedule

D = dt.date


# --- Р2-3-9: отчётность резидента, квартал получения сведений (ст. 687 п. 14 часть третья)

def test_отчётность_пример_из_докстринга():
    """Сведения налоговым органом 28.03: вариант А (квартал получения налоговым органом) даёт 15.05; резидентом 03.04 (вариант Б) даёт 15.08."""
    assert resident_voluntary_report_deadline(D(2026, 3, 28), 'A') == D(2026, 5, 15)
    assert resident_voluntary_report_deadline(D(2026, 3, 28), 'B', D(2026, 4, 3)) == D(2026, 8, 17)   # было 15.08.2026 (суббота); с I10 перенос (НК ст. 64 п. 2 ч. 2)


@pytest.mark.parametrize('month', range(1, 13))
def test_отчётность_всегда_15_число_и_после_события(month):
    """Срок при любом прочтении — 15 число и позже даты события (второй месяц после квартала)."""
    ev = D(2026, month, 10)
    for reading, resident in (('A', None), ('B', D(2026, month, 10))):
        due = resident_voluntary_report_deadline(ev, reading, resident)
        # было: due.day == 15; с I10 срок 15 числа переносится с нерабочего дня (НК ст. 64 п. 2 ч. 2): 15 число или ближайший рабочий после него
        from nk.core.calendar import next_workday
        assert due == next_workday(due.replace(day=15))
        assert due > ev


SAME_Q = [(m1, m2) for m1 in range(1, 13) for m2 in range(1, 13) if (m1 - 1) // 3 == (m2 - 1) // 3]


@pytest.mark.parametrize('month_a,month_r', SAME_Q)
def test_отчётность_один_квартал_прочтения_совпадают(month_a, month_r):
    """Если сведения получены налоговым органом и резидентом в одном квартале, оба прочтения дают один срок."""
    a = resident_voluntary_report_deadline(D(2026, month_a, 5), 'A')
    b = resident_voluntary_report_deadline(D(2026, month_a, 5), 'B', D(2026, month_r, 25))
    assert a == b


LATER_R = [(m1, m2) for m1 in range(1, 13) for m2 in range(1, 13) if m2 >= m1]


@pytest.mark.parametrize('month_a,month_r', LATER_R)
def test_отчётность_позднее_получение_резидентом_не_раньше(month_a, month_r):
    """Если резидент получил сведения не раньше налогового органа (тот же или более поздний месяц), вариант Б не даёт срок раньше варианта А."""
    a = resident_voluntary_report_deadline(D(2026, month_a, 5), 'A')
    b = resident_voluntary_report_deadline(D(2026, month_a, 5), 'B', D(2026, month_r, 25))
    assert b >= a


# --- Р2-4-22: контракты до 2009 года, малая сумма (ст. 769 п. 1 часть вторая)

@pytest.mark.parametrize('total_mult', [0.5, 1.0, 10.0])
def test_малые_контракты_до_2009_при_малой_сумме_прочтения_различаются(total_mult):
    """Контракт до 2009, сумма не более 10 000 МРП 2009 года: вариант А единовременно (до 10.04 года после начала добычи),
    вариант Б квартальный график (норма молчит, Р2-4-22)."""
    mrp09 = 1000.0
    total = total_mult * LUMP_LIMIT_MRP * mrp09 / 10.0
    # было: добыча с 2010 года; по норме ч. 2 требует начала добычи до 1 января 2009 года (НК ст. 769 п. 1 ч. 2), поэтому 2008 год
    a = schedule(total, 4000.0, 2008, 20, pre_2009_mrp=mrp09, small_old_reading='A')
    b = schedule(total, 4000.0, 2008, 20, pre_2009_mrp=mrp09, small_old_reading='B')
    assert a == {'kind': 'lump', 'due': D(2009, 4, 10), 'amount': total}
    assert b['kind'] == 'quarterly'
    assert b['installment'] * (b['quarters'] - 1) + b['last'] == pytest.approx(total)


def test_малые_контракты_до_2009_выше_предела_прочтение_не_действует():
    """Сумма выше 10 000 МРП 2009 года: часть вторая действует, прочтение малой суммы не используется (оба дают квартальный график)."""
    mrp09 = 1000.0
    total = (LUMP_LIMIT_MRP + 5) * mrp09
    # было: добыча с 2010 года; по норме ч. 2 требует начала добычи до 1 января 2009 года (НК ст. 769 п. 1 ч. 2), поэтому 2008 год
    a = schedule(total, 4000.0, 2008, 20, pre_2009_mrp=mrp09, small_old_reading='A')
    b = schedule(total, 4000.0, 2008, 20, pre_2009_mrp=mrp09, small_old_reading='B')
    assert a == b
    assert a['kind'] == 'quarterly'


@pytest.mark.parametrize('reading', ['A', 'B'])
def test_без_даты_2009_прочтение_не_действует(reading):
    """Контракт не до 2009 (pre_2009_mrp не задан): прочтение малой суммы не используется, результат одинаков."""
    base = schedule(3_000.0, 4000.0, 2012, 20, small_old_reading='A')
    assert schedule(3_000.0, 4000.0, 2012, 20, small_old_reading=reading) == base


@pytest.mark.parametrize('total_mult', [1.5, 3.0, 10.0, 50.0])
def test_квартальный_график_сумма_сходится_и_доли_не_меньше_минимума(total_mult):
    """Квартальный график: сумма долей равна итогу, последняя доля не больше остальных, число кварталов не больше min(40, контракт),
    доля не меньше 2 500 МРП (или всей суммы)."""
    mrp = 4000.0
    total = total_mult * LUMP_LIMIT_MRP * mrp   # выше предела 10 000 МРП: квартальный график
    s = schedule(total, mrp, 2012, 20)
    assert s['kind'] == 'quarterly'
    n = s['quarters']
    assert n <= min(MAX_YEARS * 4, 20)
    assert s['installment'] * (n - 1) + s['last'] == pytest.approx(total)
    assert s['last'] <= s['installment'] + 1e-6
    assert s['installment'] >= min(MIN_INSTALLMENT_MRP * mrp, total) - 1e-6
    assert n == math.ceil(total / s['installment'] - 1e-12)
