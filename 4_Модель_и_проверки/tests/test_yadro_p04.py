"""Правки ядра, пачка p04 (nk/admin/vat_refund.py): тесты по норме. Записи: docs/v5/yadro/p04.md."""
from datetime import date

import pytest

wk = lambda d: d.weekday() < 5   # как nk.applied.impvat.model.is_workday


# --- excess_refund_categories ---

def test_excess_refund_categories_exclusions_and_facts():
    from nk.admin.vat_refund import excess_refund_categories as f
    # НК ст. 125 п. 2 пп. 2): контракт на недропользование (общий) даёт право
    assert f(False, True, False, 'general') is True
    # пп. 2): «за исключением контрактов на разведку и (или) добычу общераспространенных полезных ископаемых, подземных вод и лечебных грязей»
    assert f(False, True, False, 'groundwater') is False
    assert f(False, True, False, 'therapeutic_mud') is False
    assert f(False, True, False, 'common_minerals') is False
    with pytest.raises(ValueError):
        f(False, True, False, 'mining')
    # пп. 2): контракт, не заключённый в порядке законодательства РК
    assert f(False, True, False, 'general', subsoil_contract_lawful=False) is False
    # пп. 3): долгосрочный контракт, производственное назначение, впервые вводимые
    assert f(False, False, True, 'general') is True
    assert f(False, False, True, 'general', long_term_contract=False) is False
    assert f(False, False, True, 'general', production_purpose=False) is False
    assert f(False, False, True, 'general', first_commissioning_in_rk=False) is False
    # вводная часть п. 2: «плательщикам налога»
    assert f(True, False, False, 'general') is True
    assert f(True, False, False, 'general', vat_payer=False) is False


# --- diplomatic_vat_refund_allowed ---

def test_diplomatic_vat_refund_allowed_conditions():
    from nk.admin.vat_refund import diplomatic_vat_refund_allowed as f
    # НК ст. 131 п. 3: порог 8 x 4 325 = 34 600; счёт-фактура 40 000 >= 34 600: возврат
    assert f(40_000, 4325, False, False) is True
    assert f(34_599, 4325, False, False) is False and f(34_600, 4325, False, False) is True
    # п. 2: ограничение по условиям для представительства из перечня МИД
    assert f(40_000, 4325, False, True) is True
    assert f(40_000, 4325, False, True, restriction_conditions_met=False) is False
    assert f(10_000, 4325, False, True, restriction_replaces_threshold=True) is True     # п. 3 «Если иное не установлено пунктом 2»
    assert f(10_000, 4325, False, False, restriction_replaces_threshold=True) is False    # без ограничения флаг не читается
    # п. 1: договор или взаимность, лицо, перечень МИД, территория РК
    assert f(40_000, 4325, False, False, treaty_or_reciprocity=False) is False
    assert f(40_000, 4325, False, False, diplomatic_recipient=False) is False
    assert f(40_000, 4325, False, False, mission_in_mfa_list=False) is False
    assert f(40_000, 4325, False, False, purchased_in_rk=False) is False
    # п. 4: документы; член семьи без копии аккредитации
    assert f(40_000, 4325, False, False, documents_submitted=False) is False
    assert f(40_000, 4325, False, False, family_member=True) is True
    assert f(40_000, 4325, False, False, family_member=True, accreditation_copy=False) is False
    # п. 3: «в каждом отдельном счете-фактуре и документах, подтверждающих факт оплаты»: два платежа по 20 000 < 34 600
    assert f(40_000, 4325, False, False, payment_doc_amounts=(20_000, 20_000)) is False
    assert f(40_000, 4325, False, False, payment_doc_amounts=(40_000,)) is True
    assert f(5_000, 4325, True, False, payment_doc_amounts=(5_000,)) is True              # п. 3 ч. 2 коммунальные без порога
    # п. 7, 9: налог не выделен отдельной строкой, нарушение не устранено
    assert f(40_000, 4325, False, False, vat_shown_separately=False) is False
    assert f(40_000, 4325, False, False, vat_shown_separately=False, violation_remedied=True) is True


# --- excess_in_kind_volume ---

def test_excess_in_kind_volume_account_date_negative():
    from nk.admin.vat_refund import excess_in_kind_volume as f
    # НК ст. 124 п. 1 ч. 2: излишек = переданный - подлежащий передаче = 120 - 100 = 20
    assert f(120, 100) == 20
    # п. 1 ч. 1: «При ведении лицевого счета в натуральной форме»: без такого счёта зачёта нет
    assert f(120, 100, in_kind_account=False) == 0
    # п. 1 ч. 2: «на дату проведения зачета» подлежащий передаче 110: излишек 120 - 110 = 10
    assert f(120, 100, due_on_offset_date=110) == 10
    # п. 3: зачёт min(20, 5) = 5
    assert f(120, 100, 5)['offset'] == 5
    with pytest.raises(ValueError):
        f(120, 100, -3)


# --- refund_deadline ---

def test_refund_deadline_transition_and_shift():
    from nk.admin.vat_refund import refund_deadline as f
    from nk.core.calendar import is_workday
    # НК ст. 127 п. 4: 15 рабочих дней со дня требования 01.04.2026 (ср): 22.04.2026
    assert f('simplified', date(2026, 4, 1), wk) == date(2026, 4, 22)
    # ст. 833 и ст. 434 п. 3 Кодекса 2017 года: требование 10.11.2025 в декларации за III квартал 2025, срок декларации 15.11.2025 (сб) -> 17.11.2025 (ст. 38 п. 2);
    # 15 рабочих дней после 17.11: 18-21.11 (4), 24-28.11 (9), 01-05.12 (14), 08.12 (15): 08.12.2025
    assert f('simplified', date(2025, 11, 10), wk) == date(2025, 12, 8)
    assert f('simplified', date(2025, 11, 10), wk, declaration_deadline=date(2025, 11, 15)) == date(2025, 12, 8)
    # ст. 128 п. 5, ст. 64 п. 2: срок декларации 15.08.2026 (сб) истекает 17.08.2026 (пн); 55 рабочих дней по календарю ядра (26.10 нерабочий): 03.11.2026
    assert f('thematic', date(2026, 8, 17), is_workday) == date(2026, 11, 3)
    assert f('thematic', date(2026, 8, 15), is_workday) == date(2026, 11, 3)
    # вариант А развилки Р2-4-21 (без переноса): от сб 15.08 на день раньше
    assert f('thematic', date(2026, 8, 15), is_workday, reading_64='A') == date(2026, 11, 2)
    with pytest.raises(ValueError):
        f('thematic', date(2026, 8, 15), is_workday, reading_64='C')
    with pytest.raises(ValueError):
        f('simplifed', date(2026, 4, 1), wk)


# --- refund_schedule_kind ---

def test_refund_schedule_kind_conditions_and_deadlines():
    from nk.admin.vat_refund import refund_schedule_kind as f
    big = 648_750_000_001      # > 150 000 000 x 4 325 = 648 750 000 000 (НК ст. 129 п. 7 пп. 2))
    assert f('subsoil_export', 0.0, 4325, True, True, True) == 'installments_20'
    assert f('construction', big, 4325, True, True, True) == 'lump_55_workdays'
    assert f('construction', 100_000_000, 4325, True, True, True) == 'installments_20'
    # п. 7: вид вне перечня
    with pytest.raises(ValueError):
        f('mining', 0.0, 4325, True, True, True)
    # п. 1 пп. 1): общераспространённые, подземные воды, лечебные грязи
    assert f('subsoil_export', 0.0, 4325, True, True, True, subsoil_contract_kind='groundwater') is None
    # п. 7 пп. 1), 3): с учётом срока исковой давности
    assert f('subsoil_export', 0.0, 4325, True, True, True, within_limitation=False) is None
    assert f('construction', 100_000_000, 4325, True, True, True, within_limitation=False) is None
    # п. 1 пп. 2), п. 5: производственное назначение (гостиница, парковка: нет), впервые вводимые, долгосрочный контракт
    assert f('construction', big, 4325, True, True, True, production_purpose=False) is None
    assert f('construction', big, 4325, True, True, True, first_commissioning_in_rk=False) is None
    assert f('construction', big, 4325, True, True, True, long_term_contract=False) is None
    # развилка п. 7 пп. 3): покупки до 2024 года в большом инвестиционном проекте: А двадцать долей, Б возврата нет
    assert f('construction', big, 4325, True, False, True) == 'installments_20'
    assert f('construction', big, 4325, True, False, True, reading_129_p7='B') is None
    assert f('construction', 100_000_000, 4325, True, False, True, reading_129_p7='B') == 'installments_20'
    # п. 9 пп. 1): требование во II квартале 2026: заключение не позднее 05.05.2026; доли не позднее 25 числа второго месяца
    # двадцати кварталов с III квартала 2026 (25.08.2026) по II квартал 2031 (25.05.2031)
    r = f('subsoil_export', 0.0, 4325, True, True, True, claim_quarter=(2026, 2))
    assert r['kind'] == 'installments_20' and r['conclusion_by'] == date(2026, 5, 5)
    assert len(r['payments_by']) == 20 and r['payments_by'][0] == date(2026, 8, 25) and r['payments_by'][1] == date(2026, 11, 25)
    assert r['payments_by'][2] == date(2027, 2, 25) and r['payments_by'][-1] == date(2031, 5, 25)
    # п. 9 пп. 2): 55 рабочих дней (пн-пт) после 17.08.2026 (пн): 11 полных недель со вт 18.08 по пн 02.11.2026
    r = f('construction', big, 4325, True, True, True, last_declaration_date=date(2026, 8, 17), is_workday=wk)
    assert r == {'kind': 'lump_55_workdays', 'refund_by': date(2026, 11, 2)}


# --- refundable_excess ---

def test_refundable_excess_constant_by_shares_and_transport():
    from nk.admin.vat_refund import refundable_excess as f
    # НК ст. 126 п. 1 пп. 1): постоянная реализация: вся сумма превышения 1 000 000; пп. 2) непостоянная: зачёт по нулевому обороту 300 000
    assert f(1_000_000, 300_000, True) == 1_000_000 and f(1_000_000, 300_000, False) == 300_000
    # п. 2 пп. 1), ч. 2: в каждом из трёх последовательных периодов; реализация только в двух из трёх: непостоянная
    assert f(1_000_000, 300_000, True, zero_rate_shares=[0.8, 0.0, 0.9]) == 300_000
    # п. 2 пп. 2): «не менее 70 процентов»: 69,99 % непостоянная, ровно 70 % постоянная
    assert f(1_000_000, 300_000, True, zero_rate_shares=[0.8, 0.6999, 0.9]) == 300_000
    assert f(1_000_000, 300_000, False, zero_rate_shares=[0.7, 0.7, 0.7]) == 1_000_000
    # п. 2 ч. 3: удельный вес 0,4 x зачёт 2 000 000 = 800 000; по умолчанию не больше превышения 500 000
    assert f(500_000, 0, False, 0.4, 2_000_000) == 500_000
    assert f(500_000, 0, False, 0.4, 2_000_000, intl_cap_by_excess=False) == 800_000
    assert f(1_000_000, 0, False, 0.4, 2_000_000) == 800_000
    # развилка Р3.9-К126 (пример реестра): зачёт 10 000 000; международные 10 рейсов x 1 000 т x 3 000 км, внутренние 90 x 1 000 т x 100 км
    vol = {'tonnes': (10_000, 100_000), 'tonne_km': (30_000_000, 39_000_000), 'revenue': (1, 2)}
    assert f(10_000_000, 0, False, None, 10_000_000, transport_volumes=vol) == pytest.approx(1_000_000)                      # А: 10 %
    assert f(10_000_000, 0, False, None, 10_000_000, transport_volumes=vol, reading_k126='B') == pytest.approx(7_692_308, abs=1)   # Б: 76,9 %
    assert f(10_000_000, 0, False, None, 10_000_000, transport_volumes=vol, reading_k126='C') == pytest.approx(5_000_000)    # В: по выручке
    with pytest.raises(ValueError):
        f(10_000_000, 0, False, None, 10_000_000, transport_volumes=vol, reading_k126='D')


# --- simplified_refund_allowed ---

def test_simplified_refund_allowed_split_flags_and_variant():
    from nk.admin.vat_refund import simplified_refund_allowed as f
    # НК ст. 127 п. 2 пп. 1): мониторинг и нулевые обороты в году; п. 3: нет уведомления, подтверждение проверкой за 12 месяцев
    assert f(True, 0.0, False, True) is True
    assert f(True, 0.0, False, True, on_monitoring=False) is False
    assert f(True, 0.0, False, True, zero_rate_in_year=False) is False
    # п. 3 пп. 2): «по результатам налоговой проверки»
    assert f(True, 0.0, False, True, confirmed_by_audit=False) is False
    # «в течение двенадцати месяцев, предшествующих дате представления требования»: требование 15.05.2026
    assert f(True, 0.0, False, True, confirmation_date=date(2025, 6, 1), claim_date=date(2026, 5, 15)) is True
    assert f(True, 0.0, False, True, confirmation_date=date(2025, 4, 15), claim_date=date(2026, 5, 15)) is False    # 13 месяцев
    # п. 2 пп. 2): доля не менее 50 %
    assert f(False, 0.6, False, True) is True and f(False, 0.49, False, True) is False
    # развилка Р4.2-1: А нужны пп. 1) и пп. 2)
    assert f(False, 0.6, False, True, variant='A') is False
    assert f(True, 0.0, False, True, variant='A') is False
    assert f(True, 0.6, False, True, variant='A') is True
    with pytest.raises(ValueError):
        f(True, 0.6, False, True, variant='C')


# --- offset_or_refund_allowed ---

def test_offset_or_refund_allowed_art121_art122():
    from nk.admin.vat_refund import offset_or_refund_allowed as f
    # НК ст. 121 п. 4: налог (акциз, НДС, ст. 201 п. 1 пп. 1)) в период проверки не засчитывается и не возвращается
    assert f('excise_marked_goods', within_art_120_p3_p4_exception=True, operation='refund') is True
    assert f('excise_marked_goods', within_art_120_p3_p4_exception=True, operation='refund', suspended_reporting_or_audit=True) is False
    assert f('vat') is True and f('vat', suspended_reporting_or_audit=True) is False
    # ст. 122 п. 5: уплата 01.02.2026, требование 01.08.2029: давность 3 года с 2027 года (2027-2029): в срок
    assert f('tax', payment_date=date(2026, 2, 1), claim_date=date(2029, 8, 1)) is True
    assert f('tax', payment_date=date(2026, 2, 1), claim_date=date(2030, 1, 2)) is False
    assert f('tax', 3.0) is True and f('tax', 4.0) is False
    with pytest.raises(ValueError):      # 3,5 года: зависит от дня уплаты в году
        f('tax', 3.5)
    # ст. 122 п. 5 ч. 2: госпошлина три года со дня уплаты, независимо от пяти лет давности
    assert f('state_duty', 2.9, 5, within_art_120_p3_p4_exception=True, operation='refund') is True
    assert f('state_duty', 4.0, 5, within_art_120_p3_p4_exception=True, operation='refund') is False
    assert f('state_duty', None, 5, within_art_120_p3_p4_exception=True, operation='refund',
             payment_date=date(2026, 3, 10), claim_date=date(2029, 3, 13)) is False
    # было: требование 11.03.2029 поздно (срок 10.03.2029); с I10 10.03.2029 суббота, срок переносится на 12.03.2029 (закон «О правовых актах» ст. 14 п. 3 ч. 2)
    assert f('state_duty', None, 5, within_art_120_p3_p4_exception=True, operation='refund',
             payment_date=date(2026, 3, 10), claim_date=date(2029, 3, 12)) is True
    # ст. 121 п. 2 пп. 1): operation вне перечня
    assert f('state_duty', within_art_120_p3_p4_exception=True, operation='refund') is True
    with pytest.raises(ValueError):
        f('state_duty', within_art_120_p3_p4_exception=True, operation='зачёт')
    # ст. 120 п. 4 «для целей возврата»: у видов без случая п. 3 только возврат
    for k in ('consular_fee', 'road_transit_fee', 'subsoil_license_land_fee', 'wildlife_fee'):
        assert f(k, within_art_120_p3_p4_exception=True, operation='refund') is True, k
        assert f(k, within_art_120_p3_p4_exception=True, operation='offset') is False, k
    # регистрационный сбор: п. 3 пп. 1) зачёт и возврат, п. 4 пп. 3) только возврат
    assert f('registration_fee', within_art_120_p3_p4_exception=True, operation='offset') is True
    assert f('registration_fee', within_art_120_p3_p4_exception=True, operation='offset', art_120_case='p4') is False
    assert f('registration_fee', within_art_120_p3_p4_exception=True, operation='refund', art_120_case='p4') is True
    # ст. 120 п. 4 пп. 1), 2), ст. 122 п. 1: штраф только возвращается
    assert f('fine', within_art_120_p3_p4_exception=True, operation='refund') is True
    assert f('fine', within_art_120_p3_p4_exception=True, operation='offset') is False
