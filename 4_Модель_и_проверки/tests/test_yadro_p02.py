"""Правки ядра, пачка p02: nk/admin/np_invoice.py, nk/admin/obligation.py (записи в docs/v5/yadro/p02.md)."""
from datetime import date

import pytest

from nk.admin import np_invoice as npi
from nk.admin import obligation as ob


# ---- np_invoice.buyer_request_in_time (НК ст. 208 п. 1, 2, 4) ----

def test_buyer_request_before_turnover_not_in_term():
    # ст. 208 п. 4: срок «с даты совершения поставщиком оборота»: требование 01.03 к обороту 02.03 в срок не входит
    assert npi.buyer_request_in_time(date(2026, 3, 2), date(2026, 3, 2), 'simplified_regime', 'cash_register_receipt')
    assert not npi.buyer_request_in_time(date(2026, 3, 2), date(2026, 3, 1), 'simplified_regime', 'cash_register_receipt')


def test_buyer_request_case_typo_refused():
    # переключатель case: опечатка не считается «поставщиком вне п. 1»
    with pytest.raises(ValueError):
        npi.buyer_request_in_time(date(2026, 3, 2), date(2026, 3, 5), 'simplified_regim', 'cash_register_receipt')
    assert not npi.buyer_request_in_time(date(2026, 3, 2), date(2026, 3, 5), 'other', 'cash_register_receipt')


def test_buyer_request_personal_property():
    # ст. 208 п. 1 последний абзац: личное имущество физлица (в том числе ИП): п. 1 не применяется, права по п. 4 нет
    d = date(2026, 3, 2)
    assert npi.buyer_request_in_time(d, date(2026, 3, 5), 'simplified_regime', 'cash_register_receipt')
    assert not npi.buyer_request_in_time(d, date(2026, 3, 5), 'simplified_regime', 'cash_register_receipt', personal_property_sale=True)


def test_buyer_request_art_131_buyer():
    # ст. 208 п. 2 ч. 2: пп. 1), 2) не применяются к лицам ст. 131 п. 1: счёт-фактура обязательна, случая для права требования нет
    d = date(2026, 3, 2)
    assert npi.buyer_request_in_time(d, date(2026, 3, 10), 'simplified_regime', 'cash_register_receipt')
    assert not npi.buyer_request_in_time(d, date(2026, 3, 10), 'simplified_regime', 'cash_register_receipt', buyer_art_131_p1=True)
    assert npi.buyer_request_in_time(d, date(2026, 3, 10), 'conformity_assessment', 'e_money_individual')
    assert not npi.buyer_request_in_time(d, date(2026, 3, 10), 'conformity_assessment', 'e_money_individual', buyer_art_131_p1=True)
    # пп. 4) (билет) часть вторая не затрагивает
    assert npi.buyer_request_in_time(d, date(2026, 3, 10), 'intl_cargo_transport', 'passenger_ticket', buyer_art_131_p1=True)


def test_buyer_request_kept():
    # совпавшие строки: 15-й день в сроке (02.03 + 15 = 17.03), 16-й нет
    d = date(2026, 3, 2)
    assert npi.buyer_request_in_time(d, date(2026, 3, 17), 'simplified_regime', 'cash_register_receipt')
    assert not npi.buyer_request_in_time(d, date(2026, 3, 18), 'simplified_regime', 'cash_register_receipt')


# ---- np_invoice.paper_entry_deadline (НК ст. 209 п. 1, ст. 64 п. 2) ----

def test_paper_entry_b_without_calendar_shifts():
    # ст. 64 п. 2 ч. 2: 07.02.2026 + 15 = 22.02.2026, воскресенье -> понедельник 23.02.2026 и без переданного календаря
    from nk.core.calendar import is_workday
    assert npi.paper_entry_deadline('technical_errors', date(2026, 2, 7), is_workday, 'B') == date(2026, 2, 23)
    assert npi.paper_entry_deadline('technical_errors', date(2026, 2, 7), None, 'B') == date(2026, 2, 23)
    # было: умолчание А без переноса 22.02.2026; по заданию I7 умолчание Б (одно с nk/nds/invoice.py::paper_entry_deadline, ст. 492 п. 1): 23.02.2026
    assert npi.paper_entry_deadline('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
    assert npi.paper_entry_deadline('technical_errors', date(2026, 2, 7), None, 'A') == date(2026, 2, 22)     # вариант А без переноса


def test_paper_entry_reading_typo_refused():
    from nk.core.calendar import is_workday
    with pytest.raises(ValueError):
        npi.paper_entry_deadline('technical_errors', date(2026, 2, 7), is_workday, 'C')


def test_paper_entry_electronic_day():
    # 02.03.2026 + 15 = 17.03.2026 (вторник), ввод электронный, до 24 часов этого дня (ст. 64 п. 2 пп. 2))
    assert npi.paper_entry_deadline('technical_errors', date(2026, 3, 2)) == date(2026, 3, 17)
    assert npi.paper_entry_deadline('technical_errors', date(2026, 3, 2), None, 'B') == date(2026, 3, 17)


# ---- obligation.emergency_suspension_end (НК ст. 91 п. 4, 5) ----

def test_emergency_in_zone_and_affected():
    # п. 4 ч. 2 пп. 2): пострадавший, в том числе в зоне: месяц со дня завершения, 15.03.2026 -> 15.04.2026
    assert ob.emergency_suspension_end(date(2026, 3, 15), True, 1) == date(2026, 3, 15)
    assert ob.emergency_suspension_end(date(2026, 3, 15), True, 1, affected=True) == date(2026, 4, 15)


def test_emergency_outside_zone_not_affected():
    # п. 4 ч. 2: вне зоны и не пострадал: приостановления нет
    assert ob.emergency_suspension_end(date(2026, 3, 15), False, 1) == date(2026, 4, 15)
    assert ob.emergency_suspension_end(date(2026, 3, 15), False, 1, affected=False) is None


def test_emergency_shorter_than_month():
    # «не более одного месяца»: 14 дней, 15.03 + 14 = 29.03.2026
    assert ob.emergency_suspension_end(date(2026, 3, 15), False, 1, days_after=14) == date(2026, 3, 29)
    assert ob.emergency_suspension_end(date(2026, 3, 15), False, 1, days_after=60) == date(2026, 4, 15)


def test_emergency_local_list():
    # п. 5: основание: перечень местного исполнительного органа
    assert ob.emergency_suspension_end(date(2026, 3, 15), False, 1, in_local_list=False) is None


def test_emergency_securing_reading():
    # Р3.9-41: А все способы обеспечения приостановлены; Б (каз. текст) способ обеспечения по ст. 84 не приостановлен
    assert ob.emergency_suspension_end(date(2026, 3, 15), True, 1, securing_measure=True) == date(2026, 3, 15)
    assert ob.emergency_suspension_end(date(2026, 3, 15), True, 1, securing_measure=True, reading='B') is None
    assert ob.emergency_suspension_end(date(2026, 3, 15), True, 1, reading='B') == date(2026, 3, 15)
    with pytest.raises(ValueError):
        ob.emergency_suspension_end(date(2026, 3, 15), True, 1, reading='C')


# ---- obligation.limitation_expiry (НК ст. 65 п. 2, 6, 8, 9; ст. 64 п. 2) ----

def test_limitation_years_only_3_or_5():
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 0, 0, None, None, None, True) == date(2029, 12, 31)
    with pytest.raises(ValueError):
        ob.limitation_expiry(date(2026, 12, 31), 4, 0, 0, None, None, None, True)


def test_limitation_shift_nonworking():
    # было: перенос по умолчанию (shift_nonworking=True); по норме ст. 64 п. 2 ч. 2 переносит только день окончания срока исполнения налогового
    # обязательства, а срок исковой давности ст. 65 п. 1 это период времени; переноса ст. 65 не предписывает (задание I5): умолчание без переноса,
    # перенос остаётся переключателем shift_nonworking=True.
    # 30.09.2026 + 3 года = 30.09.2029, воскресенье -> 01.10.2029 (с переключателем); 31.12.2029 понедельник, без переноса
    assert ob.limitation_expiry(date(2026, 9, 30), 3, shift_nonworking=True) == date(2029, 10, 1)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, shift_nonworking=True) == date(2029, 12, 31)
    # п. 6 пп. 3): подтверждение во II квартале 2027: 30.06.2030 (воскресенье) -> 01.07.2030 с переключателем
    assert ob.limitation_expiry(date(2027, 6, 30), 3, shift_nonworking=True) == date(2030, 7, 1)
    assert ob.limitation_expiry(date(2026, 9, 30), 3, shift_nonworking=False) == date(2029, 9, 30)
    # умолчание: было без переноса (I5: 30.09.2029, 30.06.2030); теперь перенос (развилка Р3.9-К22, решение владельца 10.12.2026: закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется, задание I9)
    assert ob.limitation_expiry(date(2026, 9, 30), 3) == date(2029, 10, 1)
    assert ob.limitation_expiry(date(2027, 6, 30), 3) == date(2030, 7, 1)


def test_limitation_extension_report_date():
    # п. 8 пп. 1): отчётность 01.06.2028, до истечения 31.12.2029 больше года: продления нет
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 1, 0, None, None, None, True) == date(2030, 12, 31)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 1, report_date=date(2028, 6, 1)) == date(2029, 12, 31)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 1, report_date=date(2029, 6, 1)) == date(2030, 12, 31)
    # пп. 2): КПН, три года
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 3, report_date=date(2028, 6, 1)) == date(2029, 12, 31)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 3, report_date=date(2029, 6, 1)) == date(2032, 12, 31)


def test_limitation_extension_not_for_taxpayer_right():
    # п. 8: продление «в части начисления и (или) пересмотра»; право на зачёт и возврат не продлевается
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 1, taxpayer_right=True) == date(2029, 12, 31)


def test_limitation_notice_served_after_expiry():
    # п. 8 пп. 5): уведомление вручено 15.01.2030, после истечения 31.12.2029: продления нет
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 0, 0, date(2030, 6, 28), None, None, True) == date(2030, 6, 28)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, open_until=date(2030, 6, 28), notice_served=date(2030, 1, 15)) == date(2029, 12, 31)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, open_until=date(2030, 6, 28), notice_served=date(2029, 11, 1)) == date(2030, 6, 28)


def test_limitation_audit_started_late():
    # п. 9 ч. 2: проверка начата 05.12.2029 (до 31.12.2029 оставалось 26 дней), завершена после истечения: приостановления нет
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 0, 100, None, None, None, True) == date(2030, 4, 10)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 0, 100, audit_start=date(2029, 12, 5), audit_completed=date(2030, 3, 15)) == date(2029, 12, 31)
    # начата за 60 дней: приостановление действует (31.12.2029 + 100 дней = 10.04.2030)
    assert ob.limitation_expiry(date(2026, 12, 31), 3, 0, 100, audit_start=date(2029, 11, 1), audit_completed=date(2030, 3, 15)) == date(2030, 4, 10)


# ---- obligation.penalty_amount (НК ст. 5 пп. 2), ст. 85 п. 3, ст. 171 п. 6) ----

def test_penalty_days_checked_by_dates():
    # ст. 5 пп. 2): срок 24.04, уплата 30.04: дни 25-29.04 и день уплаты = 6 дней
    v = ob.penalty_amount(1_000_000, [0.155] * 6, due=date(2026, 4, 24), paid=date(2026, 4, 30))
    assert abs(v - 1_000_000 * 1.25 * 0.155 * 6 / 365) < 1e-6          # 3 184,93
    with pytest.raises(ValueError):
        ob.penalty_amount(1_000_000, [0.155] * 5, due=date(2026, 4, 24), paid=date(2026, 4, 30))


def test_penalty_excluded_period_in_middle():
    # ст. 85 п. 3 пп. 4): освобождены дни 11-20 (ставка 20%): 1 000 000 x 1,25 x (0,10 x 10 + 0,10 x 10) / 365 = 6 849,32
    rates = [0.10] * 10 + [0.20] * 10 + [0.10] * 10
    mask = [False] * 10 + [True] * 10 + [False] * 10
    assert abs(ob.penalty_amount(1_000_000, rates, False, 365, excluded_mask=mask) - 6_849.315) < 0.01
    # без освобождения: 1 000 000 x 1,25 x (0,10 x 20 + 0,20 x 10) / 365 = 13 698,63; прежний excluded_days режет хвост (10 273,97), место задаёт excluded_mask
    assert abs(ob.penalty_amount(1_000_000, rates, False, 365, 0) - 13_698.63) < 0.01
    assert abs(ob.penalty_amount(1_000_000, rates, False, 365, 10) - 10_273.97) < 0.01


def test_penalty_emergency_first_days():
    # ст. 85 п. 3 пп. 8): ЧП в первые 10 дней (20%), дальше 20 дней по 10%: 1 000 000 x 1,25 x 0,10 x 20 / 365 = 6 849,32
    rates = [0.20] * 10 + [0.10] * 20
    assert abs(ob.penalty_amount(1_000_000, rates, excluded_mask=[True] * 10 + [False] * 20) - 6_849.315) < 0.01
    with pytest.raises(ValueError):
        ob.penalty_amount(1_000_000, rates, excluded_days=10, excluded_mask=[True] * 10 + [False] * 20)


def test_penalty_declining_balance():
    # ст. 171 п. 6 ч. 2: равные доли, остаток 1 000 000, 750 000, 500 000, 250 000 по 21 дню
    bal = [1_000_000] * 21 + [750_000] * 21 + [500_000] * 21 + [250_000] * 21
    exp = (1_000_000 + 750_000 + 500_000 + 250_000) * 1.25 * 0.155 * 21 / 365     # 27 868,15
    assert abs(ob.penalty_amount(1_000_000, [0.155] * 84, daily_unpaid=bal) - exp) < 1e-6


def test_penalty_kept():
    assert abs(ob.penalty_amount(1_000_000, [0.155] * 30) - 1_000_000 * 1.25 * 0.155 * 30 / 365) < 1e-9
    assert abs(ob.penalty_amount(1_000_000, [0.18] * 10) - 6_164.38) < 0.01


# ---- obligation.limitation_start_end (НК ст. 65 п. 3, 6, 7; ст. 122 п. 5) ----

def test_limitation_start_commissioning():
    f = ob.limitation_start_end
    assert f('commissioning', date(2026, 12, 31), date(2028, 12, 31), False) == date(2028, 12, 31)
    assert f('commissioning', date(2026, 12, 31), None, False) is None              # здания не введены: течение не началось
    # административное здание, реконструкция, здание вне РК: общее правило п. 3
    assert f('commissioning', date(2026, 12, 31), date(2028, 12, 31), production_purpose=False) == date(2026, 12, 31)
    assert f('commissioning', date(2026, 12, 31), date(2028, 12, 31), first_commissioning=False) == date(2026, 12, 31)
    assert f('commissioning', date(2026, 12, 31), date(2028, 12, 31), in_kazakhstan=False) == date(2026, 12, 31)


def test_limitation_start_export_purchases():
    f = ob.limitation_start_end
    assert f('export_start', date(2026, 12, 31), date(2029, 12, 31), False) == date(2029, 12, 31)
    assert f('export_start', date(2026, 12, 31), date(2029, 12, 31), purchased_before_export=False) == date(2026, 12, 31)


def test_limitation_start_kind_typo():
    assert ob.limitation_start_end('vat_confirmed', date(2026, 3, 31), date(2027, 6, 30), False) == date(2027, 6, 30)
    with pytest.raises(ValueError):
        ob.limitation_start_end('vat_c', date(2026, 3, 31), None, False)


def test_limitation_start_overpaid():
    # п. 7, ст. 122 п. 5: уплачено в мае 2026 за I квартал: счёт с 2027 года (после 31.12.2026); годовой налог 2025, уплачен в 2026: после 31.12.2026
    assert ob.limitation_start_end('general', date(2026, 3, 31), None, False) == date(2026, 3, 31)
    assert ob.limitation_start_end('overpaid', date(2026, 3, 31), date(2026, 5, 20)) == date(2026, 12, 31)
    assert ob.limitation_start_end('overpaid', date(2025, 12, 31), date(2026, 3, 31)) == date(2026, 12, 31)


# ---- obligation.penalty_accrues (НК ст. 85 п. 3, 4; ст. 91 п. 2; ст. 84 п. 5) ----

def test_penalty_accrues_reason_and_reading_typos():
    assert not ob.penalty_accrues({'emergency'}, 'A', False)
    with pytest.raises(ValueError):
        ob.penalty_accrues({'emergancy'}, 'A', False)
    assert not ob.penalty_accrues({'emergency_unaffected'}, 'B', False)
    with pytest.raises(ValueError):
        ob.penalty_accrues({'emergency_unaffected'}, 'C', False)


def test_penalty_accrues_emergency_deferral():
    # ст. 91 п. 2: период отсрочки (рассрочки) налогоплательщику в зоне ЧП или пострадавшему: пени не начисляются
    assert not ob.penalty_accrues({'emergency_deferral'}, 'A', False)


def test_penalty_accrues_conditions_inside_reasons():
    f = ob.penalty_accrues
    assert not f({'bank_liquidation_creditor'}, 'A', False)
    assert f({'bank_liquidation_creditor'}, 'A', False, sole_cause=False)          # пп. 1): задолженность и по другой причине
    assert f({'bank_liquidation_creditor'}, 'A', False, in_period=False)           # пп. 1): до лишения лицензии
    assert f({'property_transport_recalc_individual'}, 'A', False, individual_payer=False)   # пп. 3): юрлицо
    assert f({'property_transport_recalc_individual'}, 'A', False, after_due=False)
    assert f({'forced_share_issue'}, 'A', False, in_period=False)                  # пп. 4): после размещения
    assert f({'bankruptcy_case'}, 'A', False, in_register_part=False)              # пп. 6): сумма вне реестра
    assert f({'restructuring'}, 'A', False, in_register_part=False)                # пп. 7): вне соглашения
    assert f({'missing_person'}, 'A', False, in_period=False)                      # пп. 5): до вступления акта в силу
    assert f({'bankruptcy_case'}, 'A', False, in_period=False) and f({'restructuring'}, 'A', False, in_period=False)
    assert not f({'excess_profit_tax_old_period'}, 'A', False, in_period=False)    # пп. 2) без даты


def test_penalty_accrues_horizontal_disclosed():
    # пп. 9) ч. 2: обстоятельство, доведённое в запросе или пояснениях, ранее неизвестным не является
    f = ob.penalty_accrues
    assert f({'horizontal_explanation'}, 'A', True)
    assert not f({'horizontal_explanation'}, 'A', True, disclosed_in_request=True)
    assert not f({'horizontal_explanation'}, 'A', True, disclosed_in_explanations=True)


def test_penalty_accrues_resumed():
    # п. 4 пп. 1)-3): отказ, незаключение соглашения, отмена акта: пени и за прошлый период
    for r in ('bankruptcy_case', 'restructuring', 'missing_person'):
        assert not ob.penalty_accrues({r}, 'A', False)
        assert ob.penalty_accrues({r}, 'A', False, exemption_cancelled=True)
    assert not ob.penalty_accrues({'emergency'}, 'A', False, exemption_cancelled=True)


def test_penalty_accrues_appeal_reading():
    # Р3.9-84-1: А за время обжалования пени не начисляются; Б (по умолчанию) начисляются
    assert ob.penalty_accrues({'appeal'}, 'A', False)
    assert not ob.penalty_accrues({'appeal'}, 'A', False, appeal_reading='A')
    with pytest.raises(ValueError):
        ob.penalty_accrues({'appeal'}, appeal_reading='X')
