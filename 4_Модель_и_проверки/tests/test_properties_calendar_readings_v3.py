"""В3-12 (запуск 35, исполнитель 7): свойства календаря сроков (nk/core/calendar.py) в обоих прочтениях переноса (ст. 5 ч. 3 закона о праздниках):
'two' (по умолчанию): каждое совпадение праздника с выходным даёт свой выходной; 'one': подряд идущий блок праздников даёт один перенос.
Развилка в sources не разрешена (docs/v4/razvilki.md, календарь)."""
import datetime as dt

import pytest

from nk.core.calendar import non_working_days, next_workday, is_workday

DAYS = [dt.date(2026, 1, 1) + dt.timedelta(i) for i in range(0, 730)]   # 2026-2027


@pytest.mark.parametrize('reading', ['two', 'one'])
def test_next_workday_is_workday_not_earlier_and_monotone(reading):
    nw = [next_workday(d, reading) for d in DAYS]
    assert all(n >= d and is_workday(n, reading) for d, n in zip(DAYS, nw))
    assert all(b >= a for a, b in zip(nw, nw[1:]))


@pytest.mark.parametrize('year', [2026, 2027])
def test_one_reading_transfers_are_subset_of_two_reading(year):
    """прочтение 'one' даёт не больше нерабочих дней, чем 'two' (один перенос на блок праздников вместо переноса на каждое совпадение)."""
    assert non_working_days(year, 'one') <= non_working_days(year, 'two')


def test_difference_2026_is_only_25_march():
    """21-23 марта 2026: праздники совпали с выходными 21-22; 'two' даёт переносы 24 и 25 марта, 'one' только 24 марта."""
    diff = non_working_days(2026, 'two') - non_working_days(2026, 'one')
    assert diff == {dt.date(2026, 3, 25)}
    assert is_workday(dt.date(2026, 3, 25), 'one') and not is_workday(dt.date(2026, 3, 25), 'two')
    assert not is_workday(dt.date(2026, 3, 24), 'one') and not is_workday(dt.date(2026, 3, 24), 'two')


def test_weekends_and_holidays_off_in_both_readings_2027():
    for r in ('two', 'one'):
        off = non_working_days(2027, r)
        assert dt.date(2027, 1, 1) in off and dt.date(2027, 10, 25) in off and dt.date(2027, 12, 16) in off
        assert all(not is_workday(d, r) for d in DAYS if d.year == 2027 and d.weekday() >= 5)  # все субботы и воскресенья нерабочие
