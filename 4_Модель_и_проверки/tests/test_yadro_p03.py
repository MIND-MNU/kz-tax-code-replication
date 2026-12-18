"""Правки ядра, пачка p03: nk/admin/registration.py, nk/admin/tax_accounting.py, nk/admin/trust.py (записи в docs/v5/yadro/p03.md)."""
from datetime import date

import pytest

import nk.core.calendar as cal
from nk.admin.registration import registration_deadline


# --- registration_deadline ---

def test_registration_default_calendar_holidays():
    # НК ст. 64 п. 2 ч. 2: 21.02.2026 + 30 = 23.03.2026 (Наурыз), 24 и 25.03 перенос выходных 21, 22.03 (закон о праздниках ст. 5): 26.03.2026
    assert registration_deadline('nonresident_pe', date(2026, 2, 21)) == date(2026, 3, 26)
    assert registration_deadline('nonresident_pe', date(2026, 2, 21), cal.is_workday) == date(2026, 3, 26)
    # ст. 101 п. 5 пп. 1): пять рабочих дней с 02.03.2026: 03, 04, 05, 06, (09.03 перенос с 8 марта) 10.03.2026
    assert registration_deadline('trust_manager', date(2026, 3, 2)) == date(2026, 3, 10)
    # ст. 104 п. 5: три рабочих дня до 10.03.2026: (09.03 нерабочий) 06, 05, 04.03: 04.03.2026
    assert registration_deadline('activity_notice', date(2026, 3, 10)) == date(2026, 3, 4)
    # сохранение: 02.03.2026 + 30 = 01.04.2026 (ср), дата одна при подаче на бумаге и электронно (ст. 64 п. 2 пп. 1), 2))
    assert registration_deadline('nonresident_pe', date(2026, 3, 2), cal.is_workday) == date(2026, 4, 1)


def test_registration_art95_before_event_and_no_term():
    # ст. 95 п. 2 пп. 3), 6), 7): «до приобретения», «до открытия текущего счета»: последний день накануне 10.03.2026
    for k in ('nonresident_property_agent', 'nonresident_bank_account', 'nonresident_subsoil_shares'):
        assert registration_deadline(k, date(2026, 3, 10), cal.is_workday) == date(2026, 3, 9)
    # пп. 8), 9): обязанность без срока
    assert registration_deadline('nonresident_securities_681', date(2026, 3, 10)) is None
    assert registration_deadline('diplomatic_mission', date(2026, 3, 10)) is None
    # сохранение: пп. 1) 30 календарных дней
    assert registration_deadline('nonresident_pe', date(2026, 3, 10), cal.is_workday) == date(2026, 4, 9)


def test_registration_art95_insurer_personnel_exception():
    # ст. 95 п. 2 пп. 4): 25.02.2026 + 30 = 27.03.2026 (пт); при персонале более 183 дней пп. 4) не применяется
    assert registration_deadline('nonresident_insurer_agent', date(2026, 2, 25), cal.is_workday) == date(2026, 3, 27)
    assert registration_deadline('nonresident_insurer_agent', date(2026, 2, 25), cal.is_workday, personnel_over_183_days=True) is None


def test_registration_art101_p5_founder_not_vat_payer():
    # ст. 101 п. 5 пп. 2): учредитель не плательщик НДС: срока от даты договора нет
    assert registration_deadline('trust_manager', date(2026, 3, 2), cal.is_workday, founder_vat_payer=False) is None
    assert registration_deadline('trust_manager', date(2026, 3, 2), cal.is_workday) == date(2026, 3, 10)


def test_registration_art104_activity_and_termination():
    # ст. 104 п. 4: производство спирта и алкоголя, реализация алкоголя, производство табачных изделий: учёт по лицензии, срока уведомления нет
    for a in ('alcohol_production', 'alcohol_sale', 'tobacco_production'):
        assert registration_deadline('activity_notice', date(2026, 4, 16), cal.is_workday, activity=a) is None
    # три рабочих дня до 16.04.2026 (чт): 15, 14, 13.04: 13.04.2026
    for a in ('petrol_production', 'petrol_sale', 'tobacco_wholesale', 'gambling', 'excise_assembly', 'ecommerce'):
        assert registration_deadline('activity_notice', date(2026, 4, 16), cal.is_workday, activity=a) == date(2026, 4, 13)
    with pytest.raises(ValueError):
        registration_deadline('activity_notice', date(2026, 4, 16), activity='alcohol')
    # Р3.9-A35: прекращение 15.06.2026: А срока нет, Б три рабочих дня до (12, 11, 10.06): 10.06.2026
    assert registration_deadline('activity_notice', date(2026, 6, 15), cal.is_workday, notice='termination') is None
    assert registration_deadline('activity_notice', date(2026, 6, 15), cal.is_workday, notice='termination', termination_reading='B') == date(2026, 6, 10)
    assert registration_deadline('activity_notice', date(2026, 6, 15), cal.is_workday) == date(2026, 6, 10)
    with pytest.raises(ValueError):
        registration_deadline('activity_notice', date(2026, 6, 15), notice='stop')
    with pytest.raises(ValueError):
        registration_deadline('activity_notice', date(2026, 6, 15), notice='termination', termination_reading='C')


# --- default_allocation_method ---

def test_default_allocation_method_audit_and_switches():
    from nk.admin.tax_accounting import default_allocation_method as f
    # ст. 211 п. 4 последняя часть: метод пп. 1) по удельному весу прямых доходов применяют налоговые органы при проверке
    assert f(None, 'common', 'A') == 'direct_income'
    assert f(None, 'common', 'B') == 'direct_income'
    assert f(None, 'indirect', 'B') is None
    # вне проверки метод нормой не задан
    assert f(None, 'common', 'A', tax_audit=False) is None
    assert f('headcount', 'common', 'A', tax_audit=False) == 'headcount'
    # прямые доходы и расходы (п. 2 ч. 3) не распределяются; reading вне перечня
    with pytest.raises(ValueError):
        f(None, 'direct', 'B')
    with pytest.raises(ValueError):
        f(None, 'indirect', 'C')


# --- retention_end ---

def test_retention_end_quarter_and_agreement_date():
    from nk.admin.tax_accounting import retention_end as f
    # ст. 206 п. 3: НДС за I квартал 2026, хранение со II квартала 2026 пять лет: до 31.03.2031 (давность три года до 31.03.2029 короче)
    assert f(2026, 3, obligation_quarter=1) == date(2031, 3, 31)
    assert f(2026, 3) == date(2031, 12, 31)
    with pytest.raises(ValueError):
        f(2026, 3, obligation_quarter=5)
    # ст. 65 п. 4 пп. 2): соглашение истекло 30.06.2030: пять лет с даты истечения, 30.06.2035
    assert f(2026, 5, 'preference', agreement_end_date=date(2030, 6, 30)) == date(2035, 6, 30)
    # иное прекращение 30.06.2030: с 01.01.2031 пять лет, 31.12.2035
    assert f(2026, 5, 'preference', agreement_end_date=date(2030, 6, 30), agreement_other_termination=True) == date(2035, 12, 31)
    assert f(2026, 5, 'preference', agreement_end_year=2030) == date(2035, 12, 31)   # прежний вход по году


def test_retention_end_limitation_expiry_from_art65():
    from nk.admin.tax_accounting import retention_end as f
    from nk.admin.obligation import limitation_end_special, limitation_start_end, limitation_expiry
    # ст. 65 п. 4 пп. 1): объект преференций признан 15.03.2028: пять лет со дня признания, 15.03.2033
    assert f(2026, 5, 'preference', limitation_expiry_date=limitation_end_special('invest_deduction', date(2028, 3, 15))) == date(2033, 3, 15)
    assert f(2026, 5, 'preference') == date(2031, 12, 31)
    # ст. 65 п. 5: контракт на недропользование до 31.12.2040: пять лет после, 31.12.2045 (сверхприбыль, доля РК, ВНР или R-фактор)
    assert f(2026, 5, limitation_expiry_date=limitation_end_special('subsoil_contract', date(2040, 12, 31))) == date(2045, 12, 31)
    # ст. 65 п. 6 пп. 1): ввод в эксплуатацию в 2030 году, три года после: 31.12.2033 (суббота).
    # было 31.12.2033 (умолчание I5 без переноса); теперь перенос по умолчанию (развилка Р3.9-К22, решение владельца 10.12.2026: закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется, задание I9):
    # 01.01-02.01.2034 праздники, 03.01 воскресенье: 04.01.2034; без переноса shift_nonworking=False: 31.12.2033
    start = limitation_start_end('commissioning', date(2026, 12, 31), date(2030, 12, 31))
    assert f(2026, 3, limitation_expiry_date=limitation_expiry(start, 3)) == date(2034, 1, 4)
    assert f(2026, 3, limitation_expiry_date=limitation_expiry(start, 3, shift_nonworking=False)) == date(2033, 12, 31)
    # пп. 2): начало экспорта 2030, пять лет: 31.12.2035 (понедельник); пп. 3): подтверждение 2028, пять лет: 31.12.2033 (суббота) -> 04.01.2034 (было 31.12.2033)
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2030, 12, 31), 5)) == date(2035, 12, 31)
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2028, 12, 31), 5)) == date(2034, 1, 4)
    # ст. 65 п. 8 пп. 2): КПН, продление на три года: 2026 + 5 + 3, 31.12.2034 (воскресенье) -> 03.01.2035 (01-02.01 праздники; было 31.12.2034)
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2026, 12, 31), 5, extension_years=3)) == date(2035, 1, 3)
    # пп. 3)-6): до исполнения решения или уведомления (30.09.2032, 31.03.2032)
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2026, 12, 31), 5, open_until=date(2032, 9, 30))) == date(2032, 9, 30)
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2026, 12, 31), 5, open_until=date(2032, 3, 31))) == date(2032, 3, 31)
    # пп. 7): арбитраж завершён в 2033 (31.12.2033): пять лет, 31.12.2038; пп. 8): коллекторская услуга завершена в 2030: 31.12.2033
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2026, 12, 31), 5, arbitration_end=date(2033, 12, 31))) == date(2038, 12, 31)
    # коллекторская услуга: 31.12.2033 (суббота) -> 04.01.2034 (было 31.12.2033, перенос по умолчанию с I9)
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2026, 12, 31), 5, collector_service_year=2030)) == date(2034, 1, 4)
    # ст. 65 п. 9: приостановление на полгода (31.12.2031 + 182 дня = 30.06.2032)
    assert f(2026, 5, limitation_expiry_date=limitation_expiry(date(2026, 12, 31), 5, suspended_days=182)) == date(2032, 6, 30)
    # без входа прежний срок
    assert f(2026, 5) == date(2031, 12, 31)


# --- trust_obligor ---

def test_trust_obligor_art66():
    from nk.admin.trust import trust_obligor as f
    # ст. 66 п. 1 пп. 1): акции в управлении, возникшем иначе, чем по договору: выгодоприобретатель (учредитель)
    assert f('shares', False, False) == 'founder' and f('shares', True, False) == 'founder'
    # правило о банке-агенте (пп. 2)) виды пп. 1) не затрагивает
    assert f('shares', False, True) == 'founder'
    # пп. 1) ч. 2: акт об учреждении только при управляющем-нерезиденте без деятельности в РК
    assert f('establishment_act_property', False, False) == 'founder'
    assert f('establishment_act_property', False, False, manager_nonresident_no_activity=False) == 'manager'
    # пп. 1) абз. 6: учредитель-физлицо с обязанностью декларирования
    assert f('declaration_duty', False, False) == 'founder'
    assert f('declaration_duty', False, False, founder_has_declaration_duty=False) == 'manager'
    # пп. 2) ч. 2: банк второго уровня - налоговый агент по доходу физлица
    assert f('deposit_trust_income', False, True) == 'bank_agent'
    assert f('bank_trust_income', bank_agent_case=True) == 'bank_agent'
    assert f('deposit_trust_income', False, True, recipient='entrepreneur') == 'founder'      # пп. 1) абз. 5
    assert f('deposit_trust_income', False, True, second_tier_bank=False) == 'manager'
    assert f('deposit_trust_income', False, True, bank_is_tax_agent=False) == 'manager'
    with pytest.raises(ValueError):
        f('deposit_trust_income', False, True, recipient='person')
    # п. 5: активы инвестиционного фонда: параграф не применяется
    assert f('shares', False, False, investment_fund_assets=True) is None
    assert f('real_estate', False, False) == 'manager'


# --- founder_trust_income ---

def test_founder_trust_income_conditions():
    from nk.admin.trust import founder_trust_income as f
    # ст. 70 п. 1: дивиденды 1 000 000 - затраты управляющего 200 000 по договору и отчёту = 800 000
    assert f(1_000_000, 200_000, 70, True) == 800_000
    assert f(1_000_000, 200_000, 70, True, reimbursement_documented=False) == 1_000_000
    assert f(1_000_000, 200_000, 70, True, income_kind='other') == 1_000_000      # не дивиденды: ст. 70 не уменьшает
    # ст. 71 п. 1: только по акту об учреждении и отчёту
    assert f(1_000_000, 200_000, 71, True) == 800_000
    assert f(1_000_000, 200_000, 71, True, by_establishment_act=False) == 1_000_000
    assert f(1_000_000, 200_000, 71, True, reimbursement_documented=False) == 1_000_000
    with pytest.raises(ValueError):
        f(1_000_000, 200_000, 72, False)
    with pytest.raises(ValueError):
        f(1_000_000, 200_000, 70, True, income_kind='gain')


# --- manager_individual_options ---

def test_manager_individual_options_rate_by_activity():
    from nk.admin.trust import manager_individual_options as f
    assert f('legal', 'A').get('rate_art357') == 0.2                                # ст. 357 п. 2 пп. 5)
    assert f('legal', 'A', activity='agri').get('rate_art357') == 0.03              # пп. 1)
    assert f('legal', 'A', activity='agri_coop').get('rate_art357') == 0.06         # пп. 2)
    assert f('legal', 'A', activity='social', year=2026).get('rate_art357') == 0.05  # пп. 3) 2026
    assert f('legal', 'A', activity='social', year=2027).get('rate_art357') == 0.10  # пп. 3) с 2027
    assert f('legal', 'A', activity='bank').get('rate_art357') == 0.25              # пп. 4) банк второго уровня
    assert f('legal', 'A', activity='casino').get('rate_art357') == 0.25            # пп. 4) игорный бизнес
    assert f('legal', 'A', income_at_source=True).get('rate_art357') == 0.15        # п. 1 пп. 2)
    assert f('nonresident_individual', 'A')['rate_art682'] is True                  # ст. 69 п. 6: пп. 1) ст. 682
    with pytest.raises(ValueError):
        f('legal', 'C')


# --- heir_debt ---

def test_heir_debt_art73():
    from nk.admin.trust import heir_debt as f
    # ст. 73 п. 1: долг на день смерти 1 000 000 - 200 000 начислено после = 800 000 (наследство 3 000 000 больше)
    assert f(1_000_000, 3_000_000, False, 1.0) == 1_000_000
    assert f(1_000_000, 3_000_000, False, 1.0, debt_after_death=200_000) == 800_000
    # Р3.9-A17: умерший ИП, не ЛЧП, наследник сирота: А п. 3, без судебного акта 0, с актом 2 000 000; Б п. 2, 0
    kw = dict(heir_orphan=True, deceased_ip=True, deceased_private_practice=False)
    assert f(2_000_000, 5_000_000, **kw, court_recovery_act=True) == 2_000_000
    assert f(2_000_000, 5_000_000, **kw, orphan_reading='B') == 0
    # п. 3 ч. 3: судебного акта нет или в иске отказано: 0
    assert f(2_000_000, 5_000_000, **kw) == 0
    # п. 2: умерший ни ИП, ни ЛЧП: 0; без документа о статусе: долг в пределах наследства
    assert f(2_000_000, 5_000_000, True, 1.0) == 0
    assert f(2_000_000, 5_000_000, True, 1.0, orphan_status_document=False) == 2_000_000
    assert f(2_000_000, 5_000_000, heir_orphan=True) == 0
    with pytest.raises(ValueError):
        f(2_000_000, 5_000_000, **kw, orphan_reading='C')


# --- trust_net_income ---

def test_trust_net_income_requires_report():
    from nk.admin.trust import trust_net_income as f
    # ст. 68 п. 5: 1 000 000 - 600 000 = 400 000 по отчёту управляющего; без отчёта не определён
    assert f(1_000_000, 600_000, 0.0) == 400_000
    assert f(1_000_000, 600_000, 0.0, manager_report=False) is None
