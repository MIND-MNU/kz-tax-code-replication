"""В3-34: выжившие мутанты nk/ipn/property.py и nk/nds/zero_rate.py (запуск 07.12.2026, исполнитель 2)."""
from datetime import date
from nk.ipn.property import vehicle_gain
from nk.nds.zero_rate import ZERO_RATE_KINDS


def test_vehicle_gain_loss_is_exactly_zero():
    # НК ст. 382 п. 2 пп. 1): доход = max(цена - первоначальная стоимость, 0); убыток даёт ровно 0, а не малую положительную величину
    assert vehicle_gain(5_000_000, 6_000_000, date(2024, 1, 10), date(2026, 3, 1), registered_in_kz=False) == 0.0
    assert vehicle_gain(5_000_000, 6_000_000, date(2026, 1, 10), date(2026, 3, 1)) == 0.0


def test_zero_rate_kinds_map_to_articles_of_chapter_zero_rate():
    # НК ст. 467-473: статья по виду оборота (заголовки sources/nk/st_0467..0473.txt)
    assert ZERO_RATE_KINDS == {
        'export_goods': 467, 'intl_transport': 468, 'aircraft_fuel_foreign': 469, 'sez_goods': 470,
        'sez_border_goods': 471, 'refined_gold_to_nbk': 472, 'subsoil_goods': 473,
        'unstable_condensate': 473, 'tolling_eaeu_gas': 473}


# ---- nk/nds/credit.py (НК ст. 480-484) ----
from nk.nds import credit as cr
from nk.nds import invoice as inv
from datetime import timedelta


def test_credit_media_negative_received_gives_exact_zero():
    # НК ст. 480 п. 6 пп. 3): НДС по СМИ только в части изданий, полученных в периоде; отрицательное значение даёт 0, не 0,001
    assert cr.credit_allowed_basic(160_000, True, True, 'media_invoice', media_vat_received_in_period=-5.0) == 0.0
    assert cr.credit_allowed_basic(160_000, True, True, 'media_invoice', media_vat_received_in_period=100_000) == 100_000


def test_cash_limit_default_mrp_boundary():
    # НК ст. 482 п. 2 пп. 3): 1000 x 4 325 = 4 325 000 тг; ровно порог не причина, на 1 тг больше причина
    assert cr.not_credited_reasons(cash_payment=4_325_000) == []
    assert cr.not_credited_reasons(cash_payment=4_325_001) == ['2.3']
    assert cr.not_credited_reasons(cash_payment=4_325_500) == ['2.3']


def test_reduction_cases_pinned():
    # НК ст. 484 п. 2 пп. 1)-7)
    assert cr.REDUCTION_CASES == {1: 'not_taxable_use', 2: 'spoilage_loss', 3: 'monopoly_excess_loss', 4: 'charter_capital_contribution',
                                  5: 'subsoil_in_kind', 6: 'turnover_adjustment_464', 7: 'agri_zero_rate'}


def test_credit_adjustment_goods_default_rate_16_percent():
    # НК ст. 484 п. 5 ч. 1: ставка 16%; 1 000 000 x 0,16 = 160 000
    assert cr.credit_adjustment_goods(1_000_000) == 160_000


def test_adjusted_credit_signs_and_defaults():
    # НК ст. 480 п. 3, ст. 484 п. 8: зачёт - исключение + увеличение - уменьшение
    assert cr.adjusted_credit(100.0) == 100.0
    assert cr.adjusted_credit(100.0, increase=30.0) == 130.0
    assert cr.adjusted_credit(100.0, decrease=30.0) == 70.0
    assert cr.adjusted_credit(100.0, exclusion=40.0) == 60.0
    assert cr.adjusted_credit(100.0, increase=10.0, decrease=25.0, exclusion=5.0) == 80.0


def test_adjustment_period_case6_only():
    # НК ст. 484 п. 4: по пп. 6) п. 2 период ст. 481 п. 5, по остальным период события
    ev, p5 = (2026, 3), (2026, 5)
    assert cr.adjustment_period(6, ev, p5) == p5
    assert cr.adjustment_period(6, ev, None) == ev
    assert cr.adjustment_period(2, ev, p5) == ev


# ---- nk/nds/invoice.py (НК ст. 492, 493, 496, 499-501) ----
def test_paper_entry_deadline_reading_a_ignores_workday_function():
    # Р2-4-21: вариант А без переноса; 07.02.2026 + 15 = 22.02.2026 (воскресенье); вариант Б без is_workday по календарю ядра
    calls = []
    f = lambda d: calls.append(d) or d.weekday() < 5
    assert inv.paper_entry_deadline('technical_errors', date(2026, 2, 7), f, 'A') == date(2026, 2, 22)
    assert calls == []
    # было: вариант Б без is_workday молча без переноса (22.02); по развилке Р2-4-21 вариант Б требует переноса (ст. 64 п. 2 ч. 2):
    # без is_workday берётся календарь nk/core/calendar.py, 23.02.2026
    assert inv.paper_entry_deadline('technical_errors', date(2026, 2, 7), None, 'B') == date(2026, 2, 23)
    assert inv.paper_entry_deadline('technical_errors', date(2026, 2, 7), f, 'B') == date(2026, 2, 23)


def test_lease_remuneration_deadline_every_month():
    # НК ст. 493 п. 4: до 20 числа месяца после квартала
    exp = {1: (2026, 4), 2: (2026, 4), 3: (2026, 4), 4: (2026, 7), 5: (2026, 7), 6: (2026, 7),
           7: (2026, 10), 8: (2026, 10), 9: (2026, 10), 10: (2027, 1), 11: (2027, 1), 12: (2027, 1)}
    for m, (y, mm) in exp.items():
        assert inv.invoice_deadline('lease_remuneration', date(2026, m, 5)) == date(y, mm, 20), m


def test_invoice_on_time_boundaries_regular():
    # НК ст. 493 п. 1: от даты оборота до 15 дней включительно
    t = date(2026, 3, 10)
    assert inv.invoice_on_time('regular', t, t)
    assert inv.invoice_on_time('regular', t, t + timedelta(days=15))
    # было: 16-й день поздно; по норме 25.03.2026 нерабочий, срок переносится на 26.03 (ст. 64 п. 2); граница без переноса: reading='A'
    assert inv.invoice_on_time('regular', t, t + timedelta(days=16))
    assert not inv.invoice_on_time('regular', t, t + timedelta(days=17))
    assert not inv.invoice_on_time('regular', t, t + timedelta(days=16), reading='A')
    assert not inv.invoice_on_time('regular', t, t - timedelta(days=1))


def test_invoice_on_time_nonresident_boundaries():
    # НК ст. 493 п. 9: после уплаты НДС, не позднее 5 дней со дня уплаты (включительно с обеих сторон)
    t, pay = date(2026, 3, 1), date(2026, 3, 10)
    assert inv.invoice_on_time('nonresident_purchase', t, pay, pay)
    assert inv.invoice_on_time('nonresident_purchase', t, pay + timedelta(days=5), pay)
    # было: 6-й день поздно; по норме 15.03.2026 воскресенье, срок 16.03 (ст. 64 п. 2); граница без переноса: reading='A'
    assert inv.invoice_on_time('nonresident_purchase', t, pay + timedelta(days=6), pay)
    assert not inv.invoice_on_time('nonresident_purchase', t, pay + timedelta(days=7), pay)
    assert not inv.invoice_on_time('nonresident_purchase', t, pay + timedelta(days=6), pay, reading='A')
    assert not inv.invoice_on_time('nonresident_purchase', t, pay - timedelta(days=1), pay)


def test_joint_activity_tolerance():
    # НК ст. 496 п. 1, ст. 497 п. 2: сумма долей равна общей сумме с допуском 0,005 тг
    assert inv.joint_activity_invoice_consistent(100.0, [60.0, 40.004])
    assert not inv.joint_activity_invoice_consistent(100.0, [60.0, 40.006])
    assert inv.joint_activity_invoice_consistent(100.0, [100.0], tol=0.0)
    assert not inv.joint_activity_invoice_consistent(100.0, [100.0001], tol=0.0)


def test_electronic_invoice_nonpayer_ten_days():
    # НК ст. 499 п. 4: не плательщик: не отклонил в течение 10 календарных дней (10-й день включительно)
    assert not inv.electronic_invoice_effective(False, rejected=True, days_since_receipt=10)
    assert inv.electronic_invoice_effective(False, rejected=True, days_since_receipt=11)
    assert inv.electronic_invoice_effective(False)
