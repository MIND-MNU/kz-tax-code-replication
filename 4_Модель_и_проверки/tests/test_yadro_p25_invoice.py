"""Правки ядра, пачка p25: nk/nds/invoice.py::invoice_required, buyer_request_in_time (НК ст. 491, ст. 826 п. 3, ст. 64 п. 2)."""
from datetime import date

import pytest

from nk.nds import invoice as I


# --- invoice_required ---
def test_required_kind_vne_perechnya():
    # НК ст. 491 п. 2: чек ККМ освобождает; неизвестное значение kind: ValueError
    assert I.invoice_required(True, kind='cash_register_receipt') is False
    with pytest.raises(ValueError):
        I.invoice_required(True, kind='чек ККМ')


def test_required_826_p3_inostrannaya_kompaniya():
    # НК ст. 826 п. 3: иностранная компания (ст. 826 п. 1) продаёт товар физлицу электронной торговлей: счёт-фактура не нужна
    assert I.invoice_required(True) is True
    assert I.invoice_required(True, foreign_ecom_art_826=True) is False


def test_required_po_trebovaniyu_p4_p5():
    # НК ст. 491 п. 4, 5: требование получателя в течение 15 календарных дней (01.03 + 15 = 16.03): поставщик обязан выписать
    f = I.invoice_required
    t = date(2026, 3, 1)
    for kw in ({'kind': 'cash_register_receipt'}, {'kind': 'e_money_individual'}, {'kind': 'mobile_app_receipt'},
               {'kind': 'passenger_ticket'}, {'art_208_goods': True, 'buyer_consumer_or_micro': True}):
        assert f(True, **kw) is False      # без требования
        assert f(True, turnover_date=t, request_date=date(2026, 3, 16), **kw) is True
        assert f(True, turnover_date=t, request_date=date(2026, 3, 17), **kw) is False
    assert f(True, kind='gratuitous_to_individual', turnover_date=t, request_date=date(2026, 3, 5)) is False      # п. 2 пп. 5): права нет
    with pytest.raises(ValueError):
        f(True, kind='cash_register_receipt', request_date=date(2026, 3, 5))      # без даты оборота


def test_required_sohranenie():
    assert I.invoice_required(True) and not I.invoice_required(False)
    assert not I.invoice_required(True, personal_property_of_ip=True)
    assert I.invoice_required(True, kind='cash_register_receipt', buyer_art_131_p1=True)
    assert not I.invoice_required(True, kind='passenger_ticket', buyer_art_131_p1=True)
    assert I.invoice_required(True, kind='cash_register_receipt', art_208_goods=True, buyer_consumer_or_micro=False)


# --- buyer_request_in_time ---
def test_request_art131_i_lichnoe_imushchestvo():
    # НК ст. 491 п. 2 ч. 2: покупатель по ст. 131 п. 1: пп. 1), 2) не применяются, случая п. 4 нет; п. 1 ч. 2: личное имущество ИП
    f = I.buyer_request_in_time
    a = (date(2026, 3, 2), date(2026, 3, 5), 'cash_register_receipt', False, False)
    assert f(*a) is True
    assert f(*a, buyer_art_131_p1=True) is False
    assert f(*a, personal_property_of_ip=True) is False


def test_request_kind_vne_perechnya():
    with pytest.raises(ValueError):
        I.buyer_request_in_time(date(2026, 3, 2), date(2026, 3, 5), 'kkm_receipt', False, False)


def test_request_perenos_64_p2():
    # оборот 06.02.2026: 15-й день 21.02.2026 (сб); вариант Б: до 23.02.2026 (пн); вариант А: 21.02
    f = I.buyer_request_in_time
    assert f(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt', False, False, reading='B') is True
    # было: вариант А по умолчанию, False; по норме перенос по умолчанию, 23.02 в срок (ст. 64 п. 2)
    assert f(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt', False, False) is True
    assert f(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt', False, False, reading='A') is False
    assert f(date(2026, 2, 6), date(2026, 2, 24), 'cash_register_receipt', False, False, reading='B') is False


def test_request_sohranenie():
    f = I.buyer_request_in_time
    assert f(date(2026, 3, 1), date(2026, 3, 16), kind='cash_register_receipt')
    assert not f(date(2026, 3, 1), date(2026, 3, 17), kind='cash_register_receipt')
    assert not f(date(2026, 3, 1), date(2026, 3, 5), kind='gratuitous_to_individual')
    assert f(date(2026, 3, 1), date(2026, 3, 5), art_208_goods=True, buyer_consumer_or_micro=True)
