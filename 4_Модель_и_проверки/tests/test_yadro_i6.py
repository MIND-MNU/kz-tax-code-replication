"""Задание I6: единое правило переноса срока с нерабочего дня (НК ст. 64 п. 2 ч. 2, развилка Р2-4-21). Запись: docs/v5/yadro/i6.md.

Ожидаемые даты выписаны по норме и календарю закона «О праздниках» (sources/v4/o_prazdnikah_rus.txt), а не вызовом той же функции.
Класс О: срок исполнения налогового обязательства (НК ст. 62 п. 2, 3), перенос по ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7).
Класс Н: срок права (не обязательства); ст. 64 п. 2 сама не переносит, перенос даёт закон «О правовых актах» ст. 14 п. 3
(sources/v4/o_pravovyh_aktah_rus.txt строка 205), применимость которого к налоговым срокам спорна (НК ст. 22 п. 1, 4); умолчание оставлено."""
from datetime import date

from nk.core.calendar import is_workday


def test_i6_refund_deadline_thematic_otschet_ot_perenesennogo_sroka_deklaracii():
    # НК ст. 128 п. 5 (sources/nk/st_0128.txt строка 9): 55 рабочих дней, «следующих за днем истечения срока представления декларации».
    # Срок декларации (ст. 505 п. 1, 15.08.2026, суббота) это срок исполнения обязательства (ст. 62 п. 2 пп. 5)), по ст. 64 п. 2 ч. 2 он
    # истекает 17.08.2026 (пн). 55 рабочих дней с 18.08.2026: август 18-21 (4), 24-28 (9), 31.08-04.09 (14), сентябрь 19, 24, 29, 02.10 (34),
    # октябрь 09 (39), 16 (44), 23 (49); 25.10.2026 воскресенье, праздник, выходной переносится на 26.10 (ст. 5 ч. 3 закона о праздниках);
    # 27-30.10 (53), 02.11 (54), 03.11 (55).
    from nk.admin.vat_refund import refund_deadline
    assert refund_deadline('thematic', date(2026, 8, 15), is_workday) == date(2026, 11, 3)
    # без переноса срока декларации (вариант А): отсчёт с 17.08: 02.11.2026
    assert refund_deadline('thematic', date(2026, 8, 15), is_workday, reading_64='A') == date(2026, 11, 2)


def test_i6_O_likvidacionnaya_otchetnost_i_uchet_s_perenosom():
    from nk.admin.closure import closure_report_deadline
    from nk.admin.registration import registration_deadline
    # НК ст. 78 п. 3: 15 календарных дней со дня постановки на учёт: 06.02.2026 + 15 = 21.02.2026 (сб) -> 23.02.2026 (пн), ст. 64 п. 2 ч. 2
    assert closure_report_deadline('pe_transfer', date(2026, 2, 6), is_workday) == date(2026, 2, 23)
    # НК ст. 95 п. 2 пп. 1): 30 календарных дней: 27.02.2026 + 30 = 29.03.2026 (вс) -> 30.03.2026; постановка на учёт: ст. 62 п. 2 пп. 1)
    assert registration_deadline('nonresident_pe', date(2026, 2, 27)) == date(2026, 3, 30)


def test_i6_N_srok_prava_umolchanie_ostavleno():
    from nk.nds.invoice import buyer_request_in_time
    from nk.nonres.treaty_refund import filing_window
    from nk.subsoil.ant import right_period_ok
    # НК ст. 491 п. 4: право получателя, 15 календарных дней с даты оборота: 06.02.2026 + 15 = 21.02.2026 (сб); по закону о правовых актах
    # ст. 14 п. 3 последний день 23.02.2026 (пн); без переноса 21.02.2026
    assert buyer_request_in_time(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt') is True
    assert buyer_request_in_time(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt', reading='A') is False
    # НК ст. 699 п. 8, ст. 65 п. 2, 3: налог уплачен в 2025 году, три года после окончания периода: 31.12.2028 (вс), 01-02.01.2029 праздники:
    # с переносом 03.01.2029, без переноса 31.12.2028
    assert filing_window('works_services', date(2025, 3, 1), tax_paid_date=date(2025, 3, 1))[1] == date(2029, 1, 3)
    assert filing_window('works_services', date(2025, 3, 1), tax_paid_date=date(2025, 3, 1), shift_to_workday=False)[1] == date(2028, 12, 31)
    # НК ст. 812 п. 1 ч. 3: уведомление о праве на АНТ не позднее 30 календарных дней с даты регистрации: 06.03.2026 + 30 = 05.04.2026 (вс)
    assert right_period_ok(True, 31, registered_on=date(2026, 3, 6), notified_on=date(2026, 4, 6)) is True
    assert right_period_ok(True, 31, registered_on=date(2026, 3, 6), notified_on=date(2026, 4, 6), reading_2421='A') is False
