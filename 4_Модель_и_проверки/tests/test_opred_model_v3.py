"""Разбор пометок локальной модели (определённость, НК ст. 27): Н3.5-23, Н3.5-24, Р3.5-5, Р3.5-6."""
from datetime import date
from nk.kpn import deduct_interest as D, income_items as I
from nk.kpn.core import RATES


def _period(start):  # налоговый период, в котором истёк трёхлетний срок
    return start.year + 3 if (start.month, start.day) != (1, 1) else start.year + 2


def test_n35_23_assignee_two_readings():
    due, assigned = date(2023, 3, 1), date(2024, 9, 1)
    a = D.doubtful_claim_start('assignee', 'other', due, assignment_date=assigned)
    b = D.doubtful_claim_start('assignee', 'other', due, assignment_date=assigned, assignee_reading='case')
    assert a == date(2024, 9, 1) and b == date(2023, 3, 2)
    assert (_period(a), _period(b)) == (2027, 2026)
    assert 10_000_000 * RATES['other'] == 2_000_000          # КПН на вычет, который сдвигается на год
    # срок не определён: обе версии дают день переуступки
    assert D.doubtful_claim_start('assignee', 'other', None, assignment_date=assigned, assignee_reading='case') == assigned
    # у реализовавшего (пп. 1)) своей отдельной нормы нет: версии не различаются
    assert D.doubtful_claim_start('seller', 'other', due, assignee_reading='case') == date(2023, 3, 2)


def test_n35_24_scope_of_p1():
    lease = 10_000_000
    assert I.doubtful_income(lease, 3.5, kind='lease') == lease                  # А: п. 2 пп. 2)
    # было 0 (вариант Б: п. 1 не называет лизинг); развилка Р3.5-6 снята по А3-52: по норме лизинг сомнителен (ст. 241 п. 2 пп. 2), 4))
    assert I.doubtful_income(lease, 3.5, kind='lease', scope='p1') == lease
    assert I.doubtful_income(lease, 3.5, kind='other', scope='p1') == lease
    assert lease * RATES['other'] == 2_000_000


def test_n35_26_dr_dividends_agent_choice():
    from nk.ipn import agent_source as A
    div = 1_000_000
    assert A.dr_dividend_withheld(div, True) == 100_000              # п. 1 применён буквально: ставка пп. 1) ст. 363, 10%
    assert A.dr_dividend_withheld(div, True, rate_variant='p3') == 50_000   # Р3.5-9 по смыслу: пп. 3), 5%
    assert A.dr_dividend_withheld(div, True, exempt=True) == 0       # случай освобождения по Кодексу (ст. 436 пп. 13))
    assert A.dr_dividend_withheld(div, False) == 150_000            # 15% по ст. 682 п. 1 пп. 5)
    assert A.dr_dividend_withheld(div, False, applies_as_duty=True) == 100_000
    assert div * A.RESIDENT_DIV_RATE_LOW == 50_000                   # налог резидента по ст. 363 пп. 3)
    assert A.dr_dividend_withheld(div, False) - div * A.RESIDENT_DIV_RATE_LOW == 100_000   # излишне удержано


def test_n35_51_dr_remit_deadline():
    from nk.ipn import agent_source as A
    import datetime as dt
    pay = dt.date(2026, 3, 5)
    assert A.dr_remit_deadline(pay) == pay
    assert A.dr_remit_deadline(pay, 'B') == dt.date(2026, 4, 27)
    assert (dt.date(2026, 4, 25) - A.dr_remit_deadline(pay)).days == 51
    assert A.dr_remit_deadline(dt.date(2026, 12, 10), 'B') == dt.date(2027, 1, 25)
    assert A.dr_remit_deadline(dt.date(2026, 3, 7)) == dt.date(2026, 3, 10)   # 8 марта (воскресенье): 9 марта выходной по ст. 5 ч. 3 закона о праздниках
