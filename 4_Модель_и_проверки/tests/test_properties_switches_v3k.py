"""В3-12 (исполнитель 7, запуск 8 от 08.12.2026, четвёртый блок): свойства развилок, которых не было в docs/v3/svoystva.md
по имени функции.

- nk/ipn/agent_source.py::dr_remit_deadline, reading A/B (Р3.5-14, Н3.5-51; ст. 354 п. 3 ч. 2): срок перечисления
  налога с дивидендов. Свойства: результат рабочий день (nk/core/calendar.py, ст. 64 п. 2 ч. 2); не раньше даты выплаты;
  вариант Б не раньше варианта А; вариант А сдвигается на рабочий день не дальше чем на 20 дней (праздники).
- nk/nds/turnover.py::lease_payment_date, reading A/B (Р3.5-11, Н3.5-39; ст. 460 п. 11 пп. 1)-3)): досрочный платёж
  лизинга. Свойства: периодический платёж и платёж до передачи не зависят от прочтения; при соблюдении ст. 213 варианты
  совпадают; вариант Б отличается от А только при несоблюдении ст. 213 (тогда срок по дате уплаты, а не по дате платежа).

Тесты проверяют только свойства кода. Какое прочтение верно по норме, решает аудит (Р3.5-11, Р3.5-14).
"""
import datetime as dt

import pytest
from hypothesis import given, settings, strategies as st

from nk.core.calendar import is_workday
from nk.ipn.agent_source import dr_remit_deadline
from nk.nds.turnover import lease_payment_date


SETTINGS = settings(max_examples=300, deadline=None)
pay_dates = st.dates(min_value=dt.date(2026, 1, 1), max_value=dt.date(2030, 12, 31))


@SETTINGS
@given(pay=pay_dates, reading=st.sampled_from(['A', 'B']))
def test_срок_перечисления_дивидендов_рабочий_день_не_раньше_выплаты(pay, reading):
    out = dr_remit_deadline(pay, reading)
    assert is_workday(out)
    assert out >= pay


@SETTINGS
@given(pay=pay_dates)
def test_срок_перечисления_дивидендов_вариант_б_не_раньше_варианта_а(pay):
    """Вариант Б: 25 календарных дней после конца месяца выплаты, вариант А: день выплаты. Б не раньше А."""
    assert dr_remit_deadline(pay, 'B') >= dr_remit_deadline(pay, 'A')


@SETTINGS
@given(pay=pay_dates)
def test_срок_перечисления_дивидендов_вариант_а_сдвиг_не_больше_20_дней(pay):
    """Вариант А переносится на ближайший рабочий день; при праздниках и выходных сдвиг короткий."""
    assert (dr_remit_deadline(pay, 'A') - pay).days <= 20


@SETTINGS
@given(pay=pay_dates)
def test_срок_перечисления_дивидендов_вариант_б_не_раньше_25_дней_после_месяца(pay):
    """Вариант Б: последний день месяца выплаты плюс 25 календарных дней, затем перенос на рабочий день (не раньше)."""
    nxt_month_first = dt.date(pay.year + (pay.month == 12), pay.month % 12 + 1, 1)
    month_end = nxt_month_first - dt.timedelta(days=1)
    assert dr_remit_deadline(pay, 'B') >= month_end + dt.timedelta(days=25)


@SETTINGS
@given(due=pay_dates, transfer=pay_dates, actual=pay_dates, art213=st.booleans(),
       part=st.sampled_from(['periodic', 'prepaid_before_transfer', 'early_repaid']))
def test_лизинг_периодический_и_предоплата_не_зависят_от_прочтения(due, transfer, actual, art213, part):
    """Периодический платёж: дата получения (due). Платёж до передачи: дата передачи. Прочтение на них не влияет."""
    a = lease_payment_date(part, due, transfer, actual, 'A', art213)
    b = lease_payment_date(part, due, transfer, actual, 'B', art213)
    if part == 'periodic':
        assert a == b == due
    if part == 'prepaid_before_transfer':
        assert a == b == transfer


@SETTINGS
@given(due=pay_dates, actual=pay_dates, transfer=pay_dates)
def test_лизинг_досрочный_при_соблюдении_213_варианты_совпадают(due, actual, transfer):
    """Если требования ст. 213 соблюдены, вариант Б не отличается от варианта А."""
    a = lease_payment_date('early_repaid', due, transfer, actual, 'A', True)
    b = lease_payment_date('early_repaid', due, transfer, actual, 'B', True)
    assert a == b == actual


@SETTINGS
@given(due=pay_dates, actual=pay_dates, transfer=pay_dates)
def test_лизинг_досрочный_без_213_вариант_б_по_дате_уплаты(due, actual, transfer):
    """Вариант Б без ст. 213: срок по дате уплаты (due), вариант А: по дате платежа (actual)."""
    assert lease_payment_date('early_repaid', due, transfer, actual, 'B', False) == due
    assert lease_payment_date('early_repaid', due, transfer, actual, 'A', False) == actual


def test_лизинг_неизвестная_часть_ошибка():
    with pytest.raises(ValueError):
        lease_payment_date('other', dt.date(2026, 1, 1), None, None, 'A', False)


def test_лизинг_каз_буквально_при_213_все_платежи_на_дату_передачи():
    """Н3.9-RK460-1, А4-28: каз. текст п. 11 только при несоблюдении ст. 213; при соблюдении п. 1 (дата передачи).
    Договор 3 x 10 000 000 тг, передача 02.02.2026, платёж со сроком 15.09.2026 погашен досрочно 16.03.2026."""
    D = dt.date
    transfer = D(2026, 2, 2)
    due = [D(2026, 6, 15), D(2026, 9, 15), D(2026, 12, 15)]
    ru = [lease_payment_date('periodic', due[0], transfer, None, 'A', True),
          lease_payment_date('early_repaid', due[1], transfer, D(2026, 3, 16), 'A', True),
          lease_payment_date('periodic', due[2], transfer, None, 'A', True)]
    kk = [lease_payment_date('periodic', due[0], transfer, None, 'K', True),
          lease_payment_date('early_repaid', due[1], transfer, D(2026, 3, 16), 'K', True),
          lease_payment_date('periodic', due[2], transfer, None, 'K', True)]
    assert ru == [D(2026, 6, 15), D(2026, 3, 16), D(2026, 12, 15)]
    assert kk == [transfer] * 3
    # при несоблюдении ст. 213 чтение K совпадает с A
    assert lease_payment_date('early_repaid', due[1], transfer, D(2026, 3, 16), 'K', False) == D(2026, 3, 16)
    # НДС 16 %: русский текст 1 600 000 в I, II, IV кварталах; каз. буквально 4 800 000 в I квартале
    assert 30_000_000 * 16 // 100 == 4_800_000 and 10_000_000 * 16 // 100 == 1_600_000
