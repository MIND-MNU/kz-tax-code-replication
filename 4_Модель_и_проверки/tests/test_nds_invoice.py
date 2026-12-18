from datetime import date
import pytest
from nk.nds.invoice import *


def test_invoice_required_491():
    assert invoice_required(True)
    assert not invoice_required(False)
    assert not invoice_required(True, personal_property_of_ip=True)
    assert not invoice_required(True, kind='cash_register_receipt')
    assert invoice_required(True, kind='cash_register_receipt', buyer_art_131_p1=True)
    assert not invoice_required(True, kind='passenger_ticket', buyer_art_131_p1=True)       # исключение только для пп. 1), 2)
    assert not invoice_required(True, art_208_goods=True, buyer_consumer_or_micro=True)
    # ст. 491 п. 2 «если иное не установлено пунктом 3»: товар ст. 208 п. 1 пп. 8)-10), покупатель ТОО не микро, чек ККМ: счёт-фактура нужна
    assert invoice_required(True, kind='cash_register_receipt', art_208_goods=True, buyer_consumer_or_micro=False)
    # право требовать счёт-фактуру: только п. 2 пп. 1), 2), п. 3, п. 5
    assert buyer_request_in_time(date(2026, 3, 1), date(2026, 3, 16), kind='cash_register_receipt')
    assert not buyer_request_in_time(date(2026, 3, 1), date(2026, 3, 17), kind='cash_register_receipt')
    assert not buyer_request_in_time(date(2026, 3, 1), date(2026, 3, 5), kind='gratuitous_to_individual')
    assert buyer_request_in_time(date(2026, 3, 1), date(2026, 3, 5), art_208_goods=True, buyer_consumer_or_micro=True)


def test_commission_495_p1():
    assert not commission_invoice_applies(False, False) and commission_invoice_applies(False, True)
    assert commission_invoice_split(1_000_000, False) == (0.0, 1_000_000)
    assert commission_invoice_split(1_000_000, True) == (1_000_000, 0.0)


def test_form_492():
    assert paper_invoice_allowed('technical_errors') and not paper_invoice_allowed('whim')
    # было 31.05.2026, по норме 31.05.2026 воскресенье -> 01.06.2026 (ст. 64 п. 2)
    assert paper_entry_deadline('emergency', date(2026, 5, 1)) == date(2026, 6, 1)
    # было 16.05.2026, по норме 16.05.2026 суббота -> 18.05.2026 (ст. 64 п. 2)
    assert paper_entry_deadline('suspended_art_88', date(2026, 5, 1)) == date(2026, 5, 18)
    assert paper_entry_deadline('no_telecom', date(2026, 5, 1)) is None
    assert foreign_currency_allowed('export_zero_rate') and not foreign_currency_allowed('domestic')
    assert invoice_mark(True) == 'сумма НДС' and invoice_mark(False) == 'Без НДС' and invoice_mark(False, place_in_kz=False) == 'Без НДС – не РК'


def test_deadlines_493():
    # было: даты без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос по умолчанию, арифметика ст. 493 проверяется вариантом 'A'
    d = date(2026, 3, 10)
    assert invoice_deadline('regular', d, reading_64='A') == date(2026, 3, 25)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert invoice_deadline('regular', d) == date(2026, 3, 26)   # 24-25.03.2026 выходные по закону «О праздниках» ст. 5
    assert invoice_deadline('utilities', d, reading_64='A') == date(2026, 4, 20)
    assert invoice_deadline('communications', date(2026, 12, 5), reading_64='A') == date(2027, 1, 20)
    assert invoice_deadline('export', d, reading_64='A') == date(2026, 3, 30)
    assert invoice_deadline('lease_remuneration', date(2026, 2, 3), reading_64='A') == date(2026, 4, 20)
    assert invoice_deadline('lease_remuneration', date(2026, 11, 3), reading_64='A') == date(2027, 1, 20)
    assert invoice_deadline('on_request', d, reading_64='A') == date(2026, 4, 9)
    assert invoice_deadline('additional_successor', d, reading_64='A') == date(2026, 9, 6)
    assert invoice_deadline('nonresident_purchase', d, payment_date=date(2026, 4, 1), reading_64='A') == date(2026, 4, 6)
    # было: 26.03 поздно; по норме 25.03.2026 нерабочий (nk/core/calendar.py), срок 26.03 (ст. 64 п. 2)
    assert invoice_on_time('regular', d, date(2026, 3, 26)) and not invoice_on_time('regular', d, date(2026, 3, 27))
    assert not invoice_on_time('regular', d, date(2026, 3, 9))
    assert invoice_on_time('media', d, date(2026, 1, 5))           # заранее на весь год
    with pytest.raises(ValueError):
        invoice_deadline('x', d, reading_64='A')


def test_special_cases_494_497():
    assert forwarder_must_issue(False)
    assert commission_invoice_turnover(116) == 116
    assert joint_activity_invoice_consistent(100, [60, 40]) and not joint_activity_invoice_consistent(100, [60, 30])


def test_corrected_additional_recall_499_501():
    assert electronic_invoice_effective(True, confirmed=True)
    assert not electronic_invoice_effective(True)
    assert electronic_invoice_effective(False, days_since_receipt=3)
    assert not electronic_invoice_effective(False, rejected=True, days_since_receipt=3)
    assert paper_confirmation_ok(registered_mail_with_notice=True) and not paper_confirmation_ok()
    assert corrected_invoice_period((2026, 3), (2026, 3), (2026, 3)) == (2026, 3)
    assert corrected_invoice_period((2026, 3), (2026, 3), (2026, 4)) == (2026, 4)
    assert successor_corrected_invoice_allowed('conversion') and not successor_corrected_invoice_allowed('merger')
    assert set(ADDITIONAL_CASES) == {1, 2}


def test_order_copy_same_day_492():
    assert order_copy_due(date(2026, 3, 3)) == date(2026, 3, 3)


def test_a54_nonresident_invoice_after_payment():
    # ст. 493 п. 9: счёт-фактура после уплаты НДС за нерезидента
    assert not invoice_on_time('nonresident_purchase', date(2026, 3, 1), date(2026, 3, 10), payment_date=date(2026, 3, 20))
    assert invoice_on_time('nonresident_purchase', date(2026, 3, 1), date(2026, 3, 22), payment_date=date(2026, 3, 20))
    # было: 26.03 поздно; по норме 20.03 + 5 = 25.03.2026 нерабочий, срок 26.03 (ст. 64 п. 2)
    assert invoice_on_time('nonresident_purchase', date(2026, 3, 1), date(2026, 3, 26), payment_date=date(2026, 3, 20))
    assert not invoice_on_time('nonresident_purchase', date(2026, 3, 1), date(2026, 3, 27), payment_date=date(2026, 3, 20))
