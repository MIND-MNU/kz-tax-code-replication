"""Правки ядра пачки p30 (нерезиденты: применение договора агентом, возврат по договору, удержание; «Астана Хаб»)."""
from datetime import date

import pytest

from nk.nonres import treaty_agent as a

OK = dict(treaty_ratified=True, residency_doc_on_time=True, residency_doc_valid=True, income_linked_to_pe=False)


# --- treaty_agent.article706_conditions ---
def test_706_p1_preserved():
    # НК ст. 706 п. 1 пп. 1)-4): все условия выполнены -> право есть; посредник без п. 2 -> нет
    assert a.article706_conditions(True, True, True, False, True, 'rus') is True
    assert a.article706_conditions(True, True, True, True, True, 'rus') is False
    assert a.article706_conditions(True, True, True, False, False, 'rus') is False


def test_706_p1_treaty_other_order():
    # НК ст. 706 п. 1: «Если иное не установлено международным договором»: условие договора не соблюдено -> права нет
    assert a.article706_conditions(final_recipient=True, treaty_extra_conditions_ok=False, **OK) is False


def test_706_other_income_goes_to_705():
    # доход от услуг: ст. 705 п. 2 (договор и документ), окончательного получателя не требуется
    assert a.article706_conditions(final_recipient=False, income_kind='other', **OK) is True
    # услуги при ПУ: ст. 705 п. 1 пп. 3) исключает
    assert a.article706_conditions(final_recipient=False, income_kind='other', **{**OK, 'income_linked_to_pe': True}) is False


def test_706_dividends_deduction():
    # НК ст. 706 п. 1: на вычеты относятся только невыплаченные вознаграждения и роялти
    assert a.article706_conditions(final_recipient=True, income_kind='dividends', moment='deduction', **OK) is False
    assert a.article706_conditions(final_recipient=True, income_kind='dividends', moment='payment', **OK) is True
    assert a.article706_conditions(final_recipient=True, income_kind='royalty', moment='deduction', **OK) is True


def test_706_p2_intermediary():
    # НК ст. 706 п. 2 пп. 1), 2): вознаграждение через посредника, оба условия -> право есть
    kw = dict(final_recipient=False, income_kind='interest', via_intermediary=True, **OK)
    assert a.article706_conditions(intermediary_contract_data=True, recipient_residency_doc_on_time=True, **kw) is True
    assert a.article706_conditions(intermediary_contract_data=False, recipient_residency_doc_on_time=True, **kw) is False
    assert a.article706_conditions(intermediary_contract_data=True, recipient_residency_doc_on_time=False, **kw) is False
    # п. 2 только о вознаграждении: роялти через посредника идёт по п. 1 пп. 4) -> нет
    kw['income_kind'] = 'royalty'
    assert a.article706_conditions(intermediary_contract_data=True, recipient_residency_doc_on_time=True, **kw) is False


def test_706_bad_switch():
    with pytest.raises(ValueError):
        a.article706_conditions(final_recipient=True, income_kind='dividend', **OK)
    with pytest.raises(ValueError):
        a.article706_conditions(final_recipient=True, moment='pay', **OK)


# --- treaty_agent.excess_withheld_refund ---
def test_excess_refund_preserved():
    # НК ст. 706 п. 5: возврат излишне удержанного 150 000 - 100 000 = 50 000
    assert a.excess_withheld_refund(150_000, 100_000, True, True, True) == 50_000


def test_excess_refund_deadline_shift_64():
    # три года от 15.09.2026 = 15.09.2029 (суббота) -> НК ст. 64 п. 2 ч. 2: понедельник 17.09.2029
    assert date(2029, 9, 15).weekday() == 5
    assert a.excess_withheld_refund(150_000, 100_000, True, True, True, date(2026, 9, 15), date(2029, 9, 17)) == 50_000
    assert a.excess_withheld_refund(150_000, 100_000, True, True, True, date(2026, 9, 15), date(2029, 9, 18)) == 0
    assert a.excess_withheld_refund(150_000, 100_000, True, True, True, date(2026, 9, 15), date(2029, 9, 17), shift_to_workday=False) == 0


def test_excess_refund_conditions():
    base = (150_000, 100_000, True, True, True)
    # ст. 706 п. 5 пп. 2): документ за другой период
    assert a.excess_withheld_refund(*base, residency_doc_for_period=False) == 0
    # ст. 706 п. 1 пп. 3): доход ПУ
    assert a.excess_withheld_refund(*base, income_linked_to_pe=True) == 0
    # ст. 706 п. 5: право у окончательного получателя; Р3.4-10 вариант kaz обратный
    assert a.excess_withheld_refund(*base, final_recipient=False) == 0
    assert a.excess_withheld_refund(*base, final_recipient=False, text='kaz') == 50_000
    # вид дохода: агент возвращает по вознаграждению (706 п. 5) и дивидендам по депозитарным распискам (707 п. 4)
    assert a.excess_withheld_refund(*base, income_kind='depositary_dividends') == 50_000
    assert a.excess_withheld_refund(*base, income_kind='royalty') == 0
    assert a.excess_withheld_refund(*base, income_kind='dividends') == 0
    with pytest.raises(ValueError):
        a.excess_withheld_refund(*base, income_kind='roylty')


# --- treaty_refund.filing_window ---
from nk.nonres import treaty_refund as t  # noqa: E402


def test_filing_window_preserved():
    # НК ст. 699 п. 7, 8, ст. 65 п. 2, 3: налог 2026, давность 3 года: 31.12.2029 (понедельник, переноса нет)
    assert t.filing_window('works_services', date(2026, 5, 15), None, False, date(2026, 3, 1)) == (date(2026, 5, 15), date(2029, 12, 31))


def test_filing_window_shift_64():
    # налог 2025: 31.12.2028 воскресенье, 01-02.01.2029 праздники (закон о праздниках ст. 3) -> НК ст. 64 п. 2 ч. 2: 03.01.2029
    assert t.filing_window('works_services', date(2025, 5, 15), None, False, date(2025, 3, 1)) == (date(2025, 5, 15), date(2029, 1, 3))
    assert t.filing_window('works_services', date(2025, 5, 15), None, False, date(2025, 3, 1), shift_to_workday=False)[1] == date(2028, 12, 31)


def test_filing_window_long_term_by_dates():
    # ст. 699 п. 7 ч. 3: контракт 01.01.2026, завершён 30.06.2026 (6 месяцев): не долгосрочный, окно с завершения
    assert t.filing_window('works_services', date(2026, 6, 30), date(2026, 3, 31), True, date(2026, 3, 1),
                           contract_signed=date(2026, 1, 1)) == (date(2026, 6, 30), date(2029, 12, 31))
    # контракт 01.01.2026, завершён 30.06.2027: долгосрочный, окно с этапа
    assert t.filing_window('works_services', date(2027, 6, 30), date(2026, 3, 31), False, date(2026, 3, 1),
                           contract_signed=date(2026, 1, 1))[0] == date(2026, 3, 31)


def test_filing_window_bad_kind():
    with pytest.raises(ValueError):
        t.filing_window('works', date(2026, 5, 15), None, False, date(2026, 3, 1))


# --- treaty_refund.assistance_request_allowed, foreign_assistance_payment (НК ст. 704) ---
def test_704_request():
    assert t.assistance_request_allowed(True, True, True, True, False, 'A') is True
    # п. 1 ч. 2: обязательство исполнено -> требования нет
    assert t.assistance_request_allowed(True, True, True, True, False, 'A', obligation_unfulfilled=False) is False
    # п. 5: давность истекла, договор определил иное -> требование возможно
    assert t.assistance_request_allowed(True, False, True, True, False, 'A') is False
    assert t.assistance_request_allowed(True, False, True, True, False, 'A', treaty_allows_after_limitation=True) is True


def test_704_payment():
    assert t.foreign_assistance_payment(True, 1000, True) == 1000
    for kw in ({'resident_obligation_abroad': False}, {'treaty_provides': False}, {'demand_issued': False}, {'reciprocity': False}):
        assert t.foreign_assistance_payment(True, 1000, True, **kw) == 0, kw   # ст. 704 п. 2, 3, 3 ч. 2, 4
    assert t.foreign_assistance_payment(True, 1000, False) == 0
    assert t.foreign_assistance_payment(True, 1000, False, treaty_allows_after_limitation=True) == 1000   # п. 5


# --- withholding.info_chain_deadlines (НК ст. 687 п. 6, 7) ---
from nk.nonres import withholding as w  # noqa: E402


def test_info_chain_preserved():
    # п. 6: 30 рабочих дней от 01.04.2026 = 18.05.2026 (праздники 1, 7, 9 мая; 9 мая суббота -> 11 мая выходной); п. 7: +5 рабочих = 25.05.2026
    c = w.info_chain_deadlines(date(2026, 4, 1), 30, 5)
    assert c == {'to_tax_office': date(2026, 5, 18), 'to_resident': date(2026, 5, 25)}


def test_info_chain_other_property_and_kaz():
    # п. 7 ч. 2: по иному имуществу (п. 1 пп. 1), 2)) передачи юрлицу и срока нет
    assert w.info_chain_deadlines(date(2026, 4, 1), 30, 5, property_kind='other_property')['to_resident'] is None
    # каз. текст п. 7 (nk2025_kaz.txt строка 15177): срока пяти рабочих дней нет
    assert w.info_chain_deadlines(date(2026, 4, 1), 30, 5, text='kaz')['to_resident'] is None
    with pytest.raises(ValueError):
        w.info_chain_deadlines(date(2026, 4, 1), property_kind='shares')


def test_info_chain_from_tax_office_receipt():
    # п. 7: пять рабочих дней со дня получения сведений налоговым органом: 10.04.2026 (пятница) -> 17.04.2026
    assert w.info_chain_deadlines(date(2026, 4, 1), 30, 5, tax_office_received=date(2026, 4, 10))['to_resident'] == date(2026, 4, 17)


def test_info_chain_calendar_reading():
    # Р3.5-15: 21-22.03.2026 (сб, вс) совпали с праздниками: 'two' нерабочие 24 и 25 марта -> 08.05.2026; 'one' только 24 марта -> 06.05.2026
    assert w.info_chain_deadlines(date(2026, 3, 20), 30, 5)['to_tax_office'] == date(2026, 5, 8)
    assert w.info_chain_deadlines(date(2026, 3, 20), 30, 5, calendar_reading='one')['to_tax_office'] == date(2026, 5, 6)


# --- nk/prefs/hub.py (НК ст. 17, 739-741, 848) ---
from nk.prefs import hub  # noqa: E402

HUB_OK = {k: True for k in hub.CONDITIONS}


def test_hub_chapter_active_start():
    # ст. 848 п. 1: с 01.01.2026; ст. 848 п. 2 пп. 3): до 01.01.2029
    assert hub.chapter_active(2025) is False
    assert hub.chapter_active(2026) is True and hub.chapter_active(2028) is True and hub.chapter_active(2029) is False


def test_hub_info_services_compliance_order():
    # ст. 741 п. 2 ч. 2: соответствие пп. 3)-5) не установлено в порядке уполномоченного органа -> 0; иначе 1 000 000 x 20% = 200 000
    assert hub.info_services_reduction({'testing': 1_000_000}, HUB_OK, 0.2) == 200_000
    assert hub.info_services_reduction({'testing': 1_000_000}, HUB_OK, 0.2, compliance_established=False) == 0


def test_hub_ip_reduction_exclusive_and_tp():
    # ст. 740 п. 2: 1 000 000 x 0,5 x 20% = 100 000 (вариант Б)
    assert hub.ip_reduction(1_000_000, 0.5, 0.2, False) == pytest.approx(100_000)
    # ст. 740 п. 1: без исключительных прав дохода от ИС нет
    assert hub.ip_reduction(1_000_000, 0.5, 0.2, False, exclusive_rights=False) == 0
    # ст. 740 п. 1 ч. 2: доход по закону о ТЦО 1 200 000: 1 200 000 x 0,5 x 20% = 120 000
    assert hub.ip_reduction(1_000_000, 0.5, 0.2, False, tp_income=1_200_000) == pytest.approx(120_000)


def test_hub_kpn_preserved():
    # ст. 739 п. 1 пп. 3): прочий доход 1 000 000: налог 200 000, уменьшение 200 000
    assert hub.hub_kpn(0, 0, {}, {}, 1_000_000, 2026)['reduction'] == pytest.approx(200_000)
    # пп. 1): ИС 1 000 000, K = 0,5: к уплате 200 000 - 100 000 = 100 000
    assert hub.hub_kpn(1_000_000, 0.5, {}, {}, 0, 2026)['to_pay'] == pytest.approx(100_000)


def test_hub_kpn_credits_345():
    # ст. 345 п. 1: удержано у источника 50 000: исчисленный 150 000, уменьшение 150 000
    r = hub.hub_kpn(0, 0, {}, {}, 1_000_000, 2026, credits=50_000)
    assert r['assessed'] == pytest.approx(150_000) and r['reduction'] == pytest.approx(150_000) and r['to_pay'] == 0


def test_hub_kpn_non_ip_object():
    # ст. 739 п. 2 (товарный знак) и ст. 740 п. 1 (нет исключительных прав): доход пп. 3), к уплате 0
    assert hub.hub_kpn(1_000_000, 0.5, {}, {}, 0, 2026, ip_object_qualifies=False)['to_pay'] == 0
    assert hub.hub_kpn(1_000_000, 0.5, {}, {}, 0, 2026, exclusive_rights=False)['to_pay'] == 0


def test_hub_kpn_no_negative():
    # ст. 739 п. 3, ст. 343: убыток по ИС -500 000 переносится по объекту; прочий 1 000 000: налог 200 000 - 200 000 = 0 (было -100 000)
    assert hub.hub_kpn(-500_000, 0.5, {}, {}, 1_000_000, 2026)['to_pay'] == 0
    # ст. 739 п. 1 пп. 2), 3): тестирование 2 000 000 без условий, прочий убыток -1 000 000: база 1 000 000, налог 200 000, уменьшение не меньше 0 (было к уплате 400 000)
    assert hub.hub_kpn(0, 0, {'testing': 2_000_000}, {}, -1_000_000, 2026)['to_pay'] == pytest.approx(200_000)


def test_hub_kpn_participant_facts_17():
    base = dict(registered_in_fund=True, total_income=1_000_000, priority_ict_income=1_000_000)
    assert hub.hub_kpn(0, 0, {}, {}, 1_000_000, 2026, participant_facts=base)['to_pay'] == 0
    # ст. 17 п. 1 пп. 1): не зарегистрирован; пп. 2): доля 85% < 90%; пп. 3): товары не собственного производства -> ст. 739 п. 4: 200 000
    for kw in ({'registered_in_fund': False}, {'priority_ict_income': 850_000}, {'own_production_goods': False}):
        assert hub.hub_kpn(0, 0, {}, {}, 1_000_000, 2026, participant_facts={**base, **kw})['to_pay'] == pytest.approx(200_000), kw
    # ст. 17 п. 1 ч. 2: связанные доходы (вознаграждение по депозитам 60 000) учитываются в доле: 850 000 + 60 000 = 910 000 >= 90%
    assert hub.hub_kpn(0, 0, {}, {}, 1_000_000, 2026, participant_facts={**base, 'priority_ict_income': 850_000, 'linked_other_income': 60_000})['to_pay'] == 0


def test_hub_kpn_before_2026():
    # ст. 848 п. 1: в 2025 году глава 82 не действует: общий порядок
    assert hub.hub_kpn(0, 0, {}, {}, 1_000_000, 2025)['to_pay'] == pytest.approx(200_000)
