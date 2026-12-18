"""Правки ядра, пачка p01 (nk/admin): тесты по норме. Записи: docs/v5/yadro/p01.md."""
from datetime import date

import pytest

wk = lambda d: d.weekday() < 5   # как nk.applied.impvat.model.is_workday


# --- nk/admin/appeal.py::appeal_review_deadline ---

def test_appeal_review_suspension_from_start_until_end():
    from nk.admin.appeal import appeal_review_deadline
    # НК ст. 195 п. 1 пп. 2): 30 рабочих дней после регистрации 02.03.2026 -> 13.04.2026 (пн-пт)
    assert appeal_review_deadline(date(2026, 3, 2), False, wk) == date(2026, 4, 13)
    # ст. 196 п. 1 пп. 2): запрос ср 04.03, ответ сб 07.03: приостановлены 04, 05, 06.03 (3 рабочих дня), срок 13.04 + 3 = 16.04
    assert appeal_review_deadline(date(2026, 3, 2), False, wk, 0, 0, 0, ((date(2026, 3, 4), date(2026, 3, 7)),)) == date(2026, 4, 16)
    # запрос сб 07.03, ответ ср 11.03: приостановлены 09, 10.03 (2 дня; 11.03 день получения не входит), срок 15.04
    assert appeal_review_deadline(date(2026, 3, 2), False, wk, 0, 0, 0, ((date(2026, 3, 7), date(2026, 3, 11)),)) == date(2026, 4, 15)


# --- nk/admin/audit_basis.py::prescription_contents ---

def test_prescription_contents_type_and_form_list():
    from nk.admin.audit_basis import prescription_contents
    # НК ст. 154 п. 1 пп. 1), 2), 3), 4), 5), 7) и п. 2 ч. 1 (вопросы): 7 реквизитов тематической проверки конкретного плательщика
    assert len(prescription_contents(True, 'thematic')) == 7
    assert 'вид и форма проверки' in prescription_contents(True, 'thematic')
    # ст. 154 п. 1 пп. 4): вид только в случаях Предпринимательского кодекса
    items = prescription_contents(True, 'thematic', type_per_business_code=False)
    assert 'вид и форма проверки' not in items and 'форма проверки' in items
    # ст. 152 п. 1: формы комплексная, тематическая, встречная, хронометражное обследование; 'documentary' вне перечня
    with pytest.raises(ValueError):
        prescription_contents(True, 'documentary')


# --- nk/admin/audit_basis.py::complex_audit_allowed ---

def test_complex_audit_allowed_limitation_and_tax_audit():
    from nk.admin.audit_basis import complex_audit_allowed as f
    # ст. 152 п. 4: нагрузка 50 % верхнего показателя < 90 %: назначается
    assert f(0.5) is True
    # ст. 152 п. 1 ч. 2: период за пределами исковой давности не проверяется
    assert f(0.5, within_limitation=False) is False
    # ст. 152 п. 3 пп. 1): период, охваченный аудитом по налогам, не включается
    assert f(0.5, period_covered_by_tax_audit=True) is False
    # ... кроме реорганизации или ликвидации
    assert f(0.5, period_covered_by_tax_audit=True, reorganization_or_liquidation=True) is True
    # ст. 152 п. 3 ч. 2: мониторинг, недропользователь, подакцизная продукция и биотопливо
    assert f(0.5, period_covered_by_tax_audit=True, monitoring=True) is True
    assert f(0.5, period_covered_by_tax_audit=True, subsoil_user=True) is True
    assert f(0.5, period_covered_by_tax_audit=True, excise_or_biofuel=True) is True
    # сохранение: 0,90 нельзя, 0,899 можно, собственное заявление снимает предел (п. 4 ч. 3)
    assert not f(0.90) and f(0.899) and f(0.95, own_request=True)


# --- nk/admin/audit_proc.py::audit_end_date ---

def test_audit_end_date_electronic_read_first():
    from nk.admin.audit_proc import audit_end_date
    # НК ст. 163 п. 7 пп. 1): ознакомление в кабинете 12.03 - вручение; личное вручение пп. 2) только при отсутствии ознакомления
    assert audit_end_date(act_delivered_personally=date(2026, 3, 15), electronic_read=date(2026, 3, 12)) == date(2026, 3, 12)
    assert audit_end_date(act_delivered_personally=date(2026, 3, 15)) == date(2026, 3, 15)


# --- nk/admin/audit_proc.py::barter_documents_ok ---

def test_barter_documents_operation_list():
    from nk.admin.audit_proc import barter_documents_ok as f
    # НК ст. 166 п. 8: бартер вне ЕАЭС: договор бартера и импортная декларация
    assert f(False, True, True, False, False, 'barter') is True
    # п. 8, 9: заём вещами вне ЕАЭС документов не имеет
    with pytest.raises(ValueError):
        f(False, False, False, True, False, 'loan_in_kind')
    # п. 9: заём вещами в ЕАЭС: договор займа и заявление о ввозе
    assert f(True, False, False, True, True, 'loan_in_kind') is True
    with pytest.raises(ValueError):
        f(True, False, False, True, True, 'leasing')


# --- nk/admin/audit_proc.py::vat_refund_amount ---

def test_vat_refund_amount_lists_and_currency_exceptions():
    from nk.admin.audit_proc import vat_refund_amount as f
    # НК ст. 166 п. 11 пп. 5): недоимка у поставщика: возврат 0
    assert f(100_000_000, ('supplier_arrears',))['refund'] == 0
    with pytest.raises(ValueError):
        f(100_000_000, ('supplier_arear',))
    # Р2-4-16 вариант Б: отказ только в затронутой части 30 млн: 100 - 30 = 70 млн
    assert f(100_000_000, ('supplier_arrears',), None, 'B', 30_000_000)['refund'] == 70_000_000
    with pytest.raises(ValueError):
        f(100_000_000, ('supplier_arrears',), None, 'C', 30_000_000)
    # п. 11 пп. 6) при экспорте: отказ на всю сумму
    assert f(100_000_000, ('currency_proceeds_missing',))['refund'] == 0
    # п. 7 ч. 2 пп. 1), 2): требование о выручке не применяется: возврат 100 млн
    assert f(100_000_000, ('currency_proceeds_missing',), psa_before_2009_unstable_condensate=True)['refund'] == 100_000_000
    assert f(100_000_000, ('currency_proceeds_missing',), offshore_psa_in_kind=True)['refund'] == 100_000_000
    # п. 7 ч. 1: нет экспорта, лизинга в ЕАЭС, давальческого сырья (превышение от строительства): основание пп. 6) неприменимо
    assert f(100_000_000, ('currency_proceeds_missing',), currency_kind='none')['refund'] == 100_000_000
    # п. 7 ч. 1 пп. 2): лизинг в ЕАЭС, не поступило только вознаграждение: основания нет; первоначальная стоимость: отказ
    assert f(100_000_000, ('currency_proceeds_missing',), currency_kind='leasing_eaeu', leasing_shortfall_in_initial_cost=False)['refund'] == 100_000_000
    assert f(100_000_000, ('currency_proceeds_missing',), currency_kind='leasing_eaeu')['refund'] == 0
    with pytest.raises(ValueError):
        f(100_000_000, (), currency_kind='экспорт')


# --- nk/admin/audit_proc.py::notification_served_date ---

def test_notification_served_date_rules():
    from nk.admin.audit_proc import notification_served_date as f
    # НК ст. 171 п. 4 пп. 1): ознакомление в кабинете 05.03 - вручение; у не зарегистрированного на портале кабинета нет
    assert f(date(2026, 3, 5), None, None, None, None, True, 'B') == date(2026, 3, 5)
    assert f(date(2026, 3, 5), None, None, None, None, False, 'B') is None
    # пп. 2): письмо вручено 20.03 без ознакомления
    assert f(None, date(2026, 3, 20), None, None, None, True, 'B') == date(2026, 3, 20)
    # направлено в кабинет 16.03 (пн), три рабочих дня 17-19.03 не истекли, письмо 17.03: вручения по пп. 2) нет
    assert f(None, date(2026, 3, 17), None, None, None, True, 'B', electronic_sent=date(2026, 3, 16)) is None
    assert f(None, date(2026, 3, 20), None, None, None, True, 'B', electronic_sent=date(2026, 3, 16)) == date(2026, 3, 20)
    # письмо вручено 20.03, кабинет открыт позже 25.03: вручено 20.03 (п. 4 пп. 2) ч. 2)
    assert f(date(2026, 3, 25), date(2026, 3, 20), None, None, None, True, 'B') == date(2026, 3, 20)
    assert f(date(2026, 3, 10), None, None, None, None, True, 'B') == date(2026, 3, 10)
    # п. 5 пп. 1): возврат письма: дата обследования 10.04; пп. 2): акт проверки вручён по акту обследования: дата возврата 01.04
    assert f(None, None, None, date(2026, 4, 10), date(2026, 4, 1), True, 'B') == date(2026, 4, 10)
    assert f(None, None, None, date(2026, 4, 10), date(2026, 4, 1), True, 'B', act_served_by_inspection=True) == date(2026, 4, 1)


# --- nk/admin/audit_proc.py::vat_audit_periods ---

def test_vat_audit_periods_quarters_kinds_and_categories():
    from nk.admin.audit_proc import vat_audit_periods as f
    # НК ст. 166 п. 3 пп. 3): периоды без проверок по НДС; 202401 уже проверен - исключается
    assert f('demand', None, 202604, [202401], None, None, None) == [202401, 202604]
    assert f('demand', None, 202604, [202401], None, None, None, checked_periods=[202401]) == [202604]
    # п. 3 пп. 4): комплексная проверка наравне с проверкой ранее возвращённого
    assert f('returned_recheck', None, None, None, [202401], None, None) == [202401]
    assert f('complex', None, None, None, [202401], None, None) == [202401]
    # п. 3: вид вне перечня
    assert f('application', 202604, None, None, None, None, None) == [202604]
    with pytest.raises(ValueError):
        f('заявление', 202604, None, None, None, None, None)
    # п. 4 пп. 1), ст. 504: строительство с января 2026, заявление за II квартал: I и II кварталы (2 периода)
    assert len(f('application', 202606, None, None, None, None, 202601)) == 2
    assert len(f('application', 202604, None, None, None, None, None)) == 1
    # п. 4 пп. 2): контракт в ноябре 2025 или в феврале 2026: I квартал 2026 (январь) в проверяемом периоде
    assert 202601 in f('application', 202606, None, None, None, None, 202511)
    assert 202601 in f('application', 202606, None, None, None, None, 202602)
    # п. 4 и для требования по ст. 129: I квартал (202601) и период требования 202604
    assert f('demand', None, 202604, None, None, None, 202603) == [202601, 202604]
    # было [202601, 202604] и без права по ст. 129; по норме п. 4 только для суммы, «предъявленной к возврату в соответствии со статьей 129» (I11b)
    assert f('demand', None, 202604, None, None, None, 202603, art129_eligible=False) == [202604]
    # ст. 129 п. 1: плательщик вне категорий - проверки по заявлению нет
    assert f('application', 202604, None, None, None, None, None, art129_eligible=False) == []


# --- nk/admin/audit_terms.py::indirect_method_applies_to_individual ---

def test_indirect_method_lost_records():
    from nk.admin.audit_terms import indirect_method_applies_to_individual as f
    # НК ст. 173 п. 5: доход 5 млн больше расходов 1 млн: по сравнению метод не применяется
    assert f(5_000_000, 1_000_000, 0) is False
    # ст. 173 п. 1: утрата учётной документации (непредставление по требованию): косвенный метод применяется
    assert f(5_000_000, 1_000_000, 0, accounting_breach_or_lost_records=True) is True


# --- nk/admin/audit_terms.py::audit_max_workdays ---

def test_audit_max_workdays_extender_lists_and_limits():
    from nk.admin.audit_terms import audit_max_workdays as f
    # НК ст. 163 п. 3 пп. 2): проверку уполномоченного органа продлевает уполномоченный орган до 160
    assert f('multi_location', 'authorized', 'authorized', '') == 160
    assert f('multi_location', 'authorized', 'tax_authority', '') == 30     # п. 1
    # п. 4 пп. 2): то же у плательщика на мониторинге: 180 / 30
    assert f('monitored', 'authorized', 'authorized', '') == 180
    assert f('monitored', 'authorized', 'higher', '') == 30
    # п. 3 пп. 1): вышестоящий налоговый орган до 160; п. 3 ч. 2: не более 180 календарных дней со дня начала:
    # с понедельника 05.01.2026 (пн-пт) 180 календарных дней = 25 полных недель + 5 дней (пн-пт): 25 x 5 + 5 = 130 рабочих дней
    assert f('multi_location', 'tax_authority', 'higher', '') == 160
    assert f('multi_location', 'tax_authority', 'higher', '', start=date(2026, 1, 5), is_workday=wk) == 130
    # крупное предпринимательство, иностранный запрос: календарного предела нет
    assert f('multi_location', 'tax_authority', 'higher', '', start=date(2026, 1, 5), is_workday=wk, large_entrepreneur=True) == 160
    assert f('multi_location', 'tax_authority', 'higher', '', start=date(2026, 1, 5), is_workday=wk, foreign_request=True) == 160
    # п. 8: тематическая по превышению НДС в сроки § 2 гл. 10, предела п. 1-2 нет
    assert f('single_location', 'tax_authority', 'tax_authority', '') == 40
    assert f('single_location', 'tax_authority', 'tax_authority', '', vat_excess_topic=True) is None
    # п. 2 пп. 1): 50 вышестоящим; перечни
    assert f('single_location', 'tax_authority', 'higher', '') == 50
    with pytest.raises(ValueError):
        f('single_location', 'court', 'higher', '')
    with pytest.raises(ValueError):
        f('single_location', 'tax_authority', 'court', '')
    # п. 9: хронометраж 30
    assert f('single_location', 'tax_authority', 'tax_authority', 'time_study') == 30
    with pytest.raises(ValueError):
        f('single_location', 'tax_authority', 'tax_authority', 'хронометраж')


# --- nk/admin/closure.py::closure_report_deadline ---

def test_closure_report_deadline_obligation_reading_and_transfer():
    import nk.core.calendar as cal
    from nk.admin.closure import closure_report_deadline as f
    # НК ст. 75 п. 2: три рабочих дня после утверждения баланса 08.07.2026 (ср): 09, 10, 13.07 -> 13.07
    assert f('liquidation', date(2026, 7, 8), cal.is_workday, 'A') == date(2026, 7, 13)
    # филиал резидента, не признанный самостоятельным плательщиком: обязанности нет
    assert f('liquidation', date(2026, 7, 8), cal.is_workday, 'A', report_obligated=False) is None
    # ст. 77 п. 4: тот же срок; переключатель вне перечня
    assert f('merger_accession', date(2026, 7, 8), cal.is_workday, 'A') == date(2026, 7, 13)
    with pytest.raises(ValueError):
        f('merger_accession', date(2026, 7, 8), cal.is_workday, 'C')
    # ст. 78 п. 3, ст. 64 п. 2 ч. 2, Р2-4-21: 06.02.2026 + 15 = 21.02.2026 (сб): Б 23.02, А 21.02
    assert f('pe_transfer', date(2026, 2, 6), cal.is_workday, 'A') == date(2026, 2, 23)
    assert f('pe_transfer', date(2026, 2, 6), cal.is_workday, 'A', calendar_transfer_reading='A') == date(2026, 2, 21)


# --- nk/admin/closure.py::closure_conditions_met ---

def test_closure_conditions_separation_audit_and_kind():
    from nk.admin.closure import closure_conditions_met as f
    # НК ст. 77 п. 6: без долгов и переплат, по итогам проведённой проверки: True; без проверки: False
    assert f(0, 0, 0, 0, 'separation') is True
    assert f(0, 0, 0, 0, 'separation', audit_conducted=False) is False
    # превышение НДС 500 000 условием п. 6 не является
    assert f(0, 0, 0, 500_000, 'separation') is True
    with pytest.raises(ValueError):
        f(0, 0, 0, 500_000, 'separator')


# --- nk/admin/deferral.py::deferral_terminated ---

def test_deferral_terminated_due_on_weekend_moved():
    from nk.admin.deferral import deferral_terminated as f
    # НК ст. 133 п. 8: просрочка 6 рабочих дней (> 5): прекращается
    assert f(6, False, False, False) is True
    # срок этапа сб 07.03.2026 -> пн 09.03 (ст. 64 п. 2); уплата 16.03 - 6-й рабочий день после субботы (пн-пт),
    # но после перенесённого срока 5 рабочих дней (10-13, 16.03): не прекращается
    assert f(0, stage_due=date(2026, 3, 7), paid_on=date(2026, 3, 16), is_workday=wk) is False
    assert f(0, stage_due=date(2026, 3, 7), paid_on=date(2026, 3, 17), is_workday=wk) is True


# --- nk/admin/deferral.py::max_term_months ---

def test_max_term_months_rus_kaz_reading():
    from nk.admin.deferral import max_term_months as f
    # НК ст. 133 п. 1 ч. 2 (рус): рассрочка участнику ГМ не более 12 месяцев; гос. текст: исключение об отсрочке, рассрочка 36
    assert f('installment', True) == 12
    assert f('installment', True, installment_reading='A') == 36
    assert f('deferral', True, installment_reading='A') == 12
    with pytest.raises(ValueError):
        f('installment', True, installment_reading='C')


# --- nk/admin/documents.py::delivery_date ---

def test_delivery_date_personal_sms_notice_kind_and_general_p3():
    from nk.admin.documents import delivery_date as f
    # НК ст. 51 п. 1: лично под роспись 02.03.2026
    assert f('personal', personal_signed=date(2026, 3, 2)) == date(2026, 3, 2)
    assert f('personal') is None
    # п. 2 пп. 2): кабинет на портале с СМС - вручено, без СМС - нет
    assert f('electronic', None, date(2026, 3, 2), None, False, None, None, False, True, False, 'A') == date(2026, 3, 2)
    assert f('electronic', None, date(2026, 3, 2), portal_cabinet_sms=False) is None
    assert f('electronic', None, date(2026, 3, 2), portal_cabinet_sms=True) == date(2026, 3, 2)
    # п. 4: уведомление о суммах периода ликвидации, проверка не по акту обследования: п. 3, дата обследования 10.04
    kw = dict(returned_mail=True, inspection_date=date(2026, 4, 10), return_date=date(2026, 3, 20))
    assert f('registered_mail', **kw, notice_kind='liquidation_sums') == date(2026, 4, 10)
    assert f('registered_mail', **kw, notice_kind='liquidation_sums', audit_on_inspection_act=True) == date(2026, 3, 20)
    # Р3.9-16 Б: уведомление о результатах проверки без акта обследования из п. 4 выпадает, п. 3: 10.04
    assert f('registered_mail', None, None, None, True, date(2026, 4, 10), date(2026, 3, 20), True, True, False, 'B') == date(2026, 4, 10)
    assert f('registered_mail', None, None, None, True, date(2026, 4, 10), date(2026, 3, 20), False, True, False, 'B') == date(2026, 4, 10)
    # А: уведомление о результатах проверки - дата возврата 20.03 (прежнее)
    assert f('registered_mail', None, None, None, True, date(2026, 4, 10), date(2026, 3, 20), True, True, False, 'A') == date(2026, 3, 20)
    with pytest.raises(ValueError):
        f('registered_mail', **kw, notice_kind='other')


# --- nk/admin/excise_control.py::marking_required ---

def test_marking_required_duty_free_purpose_and_tobacco_kinds():
    from nk.admin.excise_control import marking_required as f
    # НК ст. 175 п. 6 пп. 2): владелец магазина беспошлинной торговли, товар под процедуру беспошлинной торговли: не маркируется
    assert f('alcohol', duty_free_import=True) is None
    # тот же владелец ввозит для обычной розницы: маркировка учётно-контрольными марками (п. 3)
    assert f('alcohol', duty_free_import=True, for_duty_free_procedure=False) == 'control_stamps'
    # пп. 5): 50 сигар или 50 сигарилл физлица 30 лет не маркируются
    assert f('tobacco', individual_age=30, tobacco_kind='cigars', tobacco_qty=50) is None
    assert f('tobacco', individual_age=30, tobacco_kind='cigarillos', tobacco_qty=50) is None
    assert f('tobacco', individual_age=30, tobacco_kind='cigarillos', tobacco_qty=51) == 'identification_means'
    assert f('tobacco', individual_age=30, tobacco_kind='cigarettes', tobacco_qty=10) is None
    with pytest.raises(ValueError):
        f('tobacco', individual_age=30, tobacco_kind='Cigarettes', tobacco_qty=10)


# --- nk/admin/measures.py::execution_deadline ---

def test_execution_deadline_reading_and_emergency():
    import nk.core.calendar as cal
    from nk.admin.measures import execution_deadline as f
    # НК ст. 83 п. 2, Р-35 Б: 10 рабочих дней после 01.06.2026: 02-05, 08-12, 15.06 -> 15.06
    assert f(date(2026, 6, 1), 'individual_debt_repayment', cal.is_workday, 'B') == date(2026, 6, 15)
    with pytest.raises(ValueError):
        f(date(2026, 6, 1), 'individual_debt_repayment', cal.is_workday, 'C')
    # 30 рабочих дней после 01.06.2026 (6 июля праздник): 14.07
    assert f(date(2026, 6, 1), 'mandatory_default', cal.is_workday) == date(2026, 7, 14)
    # ст. 91 п. 4 пп. 1): ЧС 10.06-19.06 (8 рабочих дней): 30-й рабочий день 24.07
    assert f(date(2026, 6, 1), 'mandatory_default', cal.is_workday, emergency_suspension=(date(2026, 6, 10), date(2026, 6, 19))) == date(2026, 7, 24)


# --- nk/admin/measures.py::property_restriction_amount ---

def test_property_restriction_amount_limits_subjects_and_cancellation():
    from nk.admin.measures import property_restriction_amount as f
    # НК ст. 87 п. 1, Р2.1-5 А: большая из задолженности 5 000 000 и обжалуемых 20 000 000
    assert f(5_000_000, 86_500, 20_000_000, False, True, 'A') == 20_000_000
    with pytest.raises(ValueError):
        f(5_000_000, 86_500, 20_000_000, False, True, 'C')
    # ст. 5 пп. 4): предел не менее 20 МРП = 20 x 4 325 = 86 500
    assert f(100_000, 86_500, 0, False, False, 'A') == 100_000
    with pytest.raises(ValueError):
        f(100_000, 86_499, 0, False, False, 'A')
    # ст. 5 пп. 4) ч. 1: физическое лицо без предпринимательства и частной практики: основания пп. 1) нет
    assert f(5_000_000, 86_500, 0, False, False, 'A') == 5_000_000
    assert f(5_000_000, 86_500, 0, False, False, 'A', limit_subject=False) == 0
    # ст. 84 п. 4 пп. 1)-3): в реестре (соглашении) 3 000 000 из 5 000 000: 5 000 000 - 3 000 000 = 2 000 000
    assert f(5_000_000, 86_500, 0, False, False, 'A', registry_amount=3_000_000) == 2_000_000
    # пп. 4), 5): отмена полностью
    assert f(5_000_000, 86_500, 0, False, False, 'A', cancelled_fully=True) == 0


# --- nk/admin/monitoring.py::list_status_after_event ---

def test_list_status_after_event_readings_and_facts():
    from nk.admin.monitoring import list_status_after_event as f
    # Н2.1-7: А - банкротство исключает при соглашении (НК ст. 144 п. 5 ч. 3); Б - п. 6: не подлежит исключению
    assert f('bankruptcy', True) == 'excluded'
    assert f('bankruptcy', True, reading_n2_1_7='B') == 'remains'
    # п. 5 ч. 3: со дня вступления судебного акта в силу
    assert f('bankruptcy', False) == 'excluded'
    assert f('bankruptcy', False, court_act_in_force=False) == 'remains'
    # ликвидация не завершена (началась после 1 октября): остаётся
    assert f('liquidation', False) == 'excluded'
    assert f('liquidation', False, liquidation_completed=False) == 'remains'
    # п. 4: утрата критериев: А исключается, Б остаётся до конца срока перечня
    assert f('criteria_lost', False) == 'excluded'
    assert f('criteria_lost', False, criteria_reading='B') == 'remains'
    assert f('liquidation', True) == 'excluded'
    with pytest.raises(ValueError):
        f('liquidaton', True)
