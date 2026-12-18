"""Пачка p23: nk/land/tax.py (земельный налог, НК ст. 570-587, ст. 64 п. 2)."""
from datetime import date
import pytest
from nk.land import tax as L


# --- local_factor (НК ст. 582 п. 1, ст. 578 п. 4, ст. 580 п. 1) ---

def test_local_factor_enums():
    # сохранение: населённый пункт +20 %: 1,2 (ст. 582 п. 1)
    assert L.local_factor(0.2, 'settlement', '', False, 'A', '') == pytest.approx(1.2)
    # ст. 578 п. 4, Р2-11 вариант А: -50 % по ставкам ст. 576: 0,5
    assert L.local_factor(-0.5, 'rail_forest_belt', '', False, 'A', '') == pytest.approx(0.5)
    # ст. 580 п. 1, Р2-11 Б: сельхозцели, корректировки нет: 1,0
    assert L.local_factor(0.5, 'forest', '', False, 'B', 'agri') == 1.0
    with pytest.raises(ValueError):
        L.local_factor(0.2, 'moon_land', '', False, 'A', '')
    with pytest.raises(ValueError):
        L.local_factor(-0.5, 'rail_forest_belt', '', False, 'Б', '')
    with pytest.raises(ValueError):
        L.local_factor(0.5, 'forest', '', False, 'B', 'hayfield')


def test_local_factor_582_conditions():
    # ст. 582 п. 1 ч. 2: индивидуально для отдельного плательщика запрещено: базовая ставка, множитель 1
    assert L.local_factor(0.2, 'settlement', individual=True) == 1.0
    # ч. 4: не опубликовано; ч. 1: без схемы зонирования: решение без силы
    assert L.local_factor(0.2, 'settlement', published=False) == 1.0
    assert L.local_factor(0.2, 'settlement', zoning_based=False) == 1.0
    # ч. 3: принято 01.12.2025: действует в 2026 (1 + 0,2 = 1,2); принято 02.12.2025: в 2026 не действует (1,0)
    assert L.local_factor(0.2, 'settlement', decision_date=date(2025, 12, 1), tax_year=2026) == pytest.approx(1.2)
    assert L.local_factor(0.2, 'settlement', decision_date=date(2025, 12, 2), tax_year=2026) == 1.0
    assert L.local_factor(0.2, 'settlement', decision_date=date(2026, 3, 1), tax_year=2026) == 1.0
    # Р2-6: решение 15.12.2026, налог за 2028: А 1,2; Б 1,0
    assert L.local_factor(0.2, 'settlement', decision_date=date(2026, 12, 15), tax_year=2028) == pytest.approx(1.2)
    assert L.local_factor(0.2, 'settlement', decision_date=date(2026, 12, 15), tax_year=2028, late_reading='B') == 1.0
    with pytest.raises(ValueError):
        L.local_factor(0.2, 'settlement', decision_date=date(2026, 12, 15))


# --- taxable_category (НК ст. 570 п. 3) ---

def test_taxable_category_enum():
    # сохранение: сельхозземли облагаются; лесной фонд без передачи не облагается (ст. 570 п. 3 пп. 2))
    assert L.taxable_category(L.Parcel('agri', 10, granted_permanent=False)) is True
    assert L.taxable_category(L.Parcel('forest', 10)) is False
    with pytest.raises(ValueError):
        L.taxable_category(L.Parcel('zapovednik', 10, granted_permanent=False))


# --- not_payer (НК ст. 571 п. 3, 4) ---

def test_not_payer_enum():
    # ст. 571 п. 3 пп. 4): религиозное объединение не плательщик; п. 4: по участку в аренде плательщик
    assert L.not_payer('religious', False, True) is True
    assert L.not_payer('religious', True, True) is False
    assert L.not_payer('') is False
    with pytest.raises(ValueError):
        L.not_payer('religous', False, True)


# --- due (НК ст. 584 п. 2, 3; ст. 587 п. 1; ст. 64 п. 2) ---

def test_due_workday_shift():
    # за 2026 год: декларация 31.03.2027 (среда); уплата 31.03 + 10 дней = 10.04.2027 суббота -> 12.04.2027 понедельник (ст. 64 п. 2 ч. 2)
    assert date(2027, 4, 10).weekday() == 5
    assert L.due(2026, True) == {'declaration': date(2027, 3, 31), 'payment': date(2027, 4, 12)}
    # за 2027 год: 31.03.2028 пятница, 10.04.2028 понедельник: без переноса
    assert L.due(2027, True) == {'declaration': date(2028, 3, 31), 'payment': date(2028, 4, 10)}
    # за 2028 год: 31.03.2029 суббота -> декларация 02.04.2029; уплата 'statutory' 10.04.2029 (вторник), 'shifted' 02.04 + 10 = 12.04.2029
    assert date(2029, 3, 31).weekday() == 5
    assert L.due(2028, True) == {'declaration': date(2029, 4, 2), 'payment': date(2029, 4, 10)}
    assert L.due(2028, True, payment_from='shifted')['payment'] == date(2029, 4, 12)
    with pytest.raises(ValueError):
        L.due(2028, True, payment_from='x')


def test_due_ip_personal_parcel():
    # ст. 587 п. 1 пп. 1): юрлицо: декларация 31.03.2027
    assert L.due(2026, True, payer_kind='legal')['declaration'] == date(2027, 3, 31)
    # пп. 2): ИП по участку вне предпринимательской деятельности: декларации и срока нет
    assert L.due(2026, True, payer_kind='ip') == {'declaration': None, 'payment': None}
    assert L.due(2026, True, True, payer_kind='ip')['declaration'] == date(2027, 3, 31)
    with pytest.raises(ValueError):
        L.due(2026, False, payer_kind='ip')


def test_due_transfer_584_p2():
    # ст. 584 п. 2 ч. 2: передающий вносит налог до или в момент госрегистрации прав 15.06.2026
    assert L.due(2026, True, transfer_registration_date=date(2026, 6, 15))['payment'] == date(2026, 6, 15)


# --- base_rate (НК ст. 576-581) ---

def test_base_rate_azs_other_category_needs_nearby():
    # ст. 581 п. 1 ч. 2: АЗС на землях промышленности: графа 3 близлежащего пункта (Астана, строка 3: 19,30) x10, за 1 га: 19,30 x 10 x 10 000
    p = L.Parcel('industry_outside', 10, 29, use='azs', nearby_row=3)
    assert L.base_rate(p, 'A', 'rus', 'A') == pytest.approx(19.30 * 10 * 10_000)
    with pytest.raises(ValueError):
        L.base_rate(L.Parcel('industry_outside', 10, 29, use='azs'), 'A', 'rus', 'A')


def test_base_rate_switch_enums():
    # ст. 581 п. 5: x40 по ставке ст. 576 только для категории agri (Р-32, А): земли обороны 45,85 (балл 29, степь, без x40)
    p = L.Parcel('defense_agri_use', 10, 29, 'steppe', unused_agri=True)
    assert L.base_rate(p, 'A', 'rus', 'A') == pytest.approx(45.85)
    with pytest.raises(ValueError):
        L.base_rate(p, 'A', 'rus', 'Б')
    # ст. 581 п. 1 и п. 4 (Р2-А2-2, А): 19,30 x 10 x 10 = 1 930
    azs = L.Parcel('settlement', 1000, row=3, use='azs', unused_construction=True)
    assert L.base_rate(azs, 'A', 'rus', 'A') == pytest.approx(1930.0)
    with pytest.raises(ValueError):
        L.base_rate(azs, 'Б', 'rus', 'A')


def test_base_rate_581_local_decisions():
    # ст. 581 п. 1 ч. 3: АЗС в Астане 193 (19,30 x 10); уменьшение до ставки ст. 577: 19,30
    azs = L.Parcel('settlement', 1000, row=3, use='azs')
    assert L.base_rate(azs, 'A', 'rus', 'A') == pytest.approx(193.0)
    assert L.base_rate(azs, local_581_mult=1) == pytest.approx(19.30)
    with pytest.raises(ValueError):
        L.base_rate(azs, local_581_mult=0.5)          # ниже ставки ст. 577 нельзя
    # ст. 581 п. 2 ч. 4: казино в Актау (строка 4, 9,65): 96,5; уменьшение до 9,65
    cas = L.Parcel('settlement', 1000, row=4, use='casino')
    assert L.base_rate(cas, 'A', 'rus', 'A') == pytest.approx(96.5)
    assert L.base_rate(cas, local_581_mult=1) == pytest.approx(9.65)
    # ст. 581 п. 3 ч. 3: паркинг в Астане 19,30; увеличение в 10 раз: 193
    park = L.Parcel('settlement', 1000, row=3, use='parking')
    assert L.base_rate(park, 'A', 'rus', 'A') == pytest.approx(19.30)
    assert L.base_rate(park, local_581_mult=10) == pytest.approx(193.0)
    with pytest.raises(ValueError):
        L.base_rate(park, local_581_mult=11)
    with pytest.raises(ValueError):
        L.base_rate(L.Parcel('settlement', 1000, row=3), local_581_mult=2)


def test_base_rate_forest_other_use_unused_construction():
    # ст. 580 п. 2: лесной фонд для иных целей по ставкам ст. 578 (балл 29: 1 541,88 за га); ст. 581 п. 4: x10 = 15 418,8
    assert L.base_rate(L.Parcel('forest', 10, 29, protected_use='other'), 'A', 'rus', 'A') == pytest.approx(1541.88)
    assert L.base_rate(L.Parcel('forest', 10, 29, protected_use='other', unused_construction=True), 'A', 'rus', 'A') == pytest.approx(15418.8)


def test_base_rate_prescription_date():
    # ст. 581 п. 4, 5: надбавки с даты вручения предписания; до вручения ставка без надбавки
    p = L.Parcel('settlement', 1000, row=3, unused_construction=True)
    assert L.base_rate(p, 'A', 'rus', 'A') == pytest.approx(193.0)                     # 19,30 x 10
    assert L.base_rate(p, prescription_served=False) == pytest.approx(19.30)
    a = L.Parcel('agri', 10, 30, 'steppe', unused_agri=True)
    assert L.base_rate(a, 'A', 'rus', 'A') == pytest.approx(1930.0)                    # 48,25 x 40
    assert L.base_rate(a, prescription_served=False) == pytest.approx(48.25)


# --- annual_tax (НК ст. 578, 580, 581, 582 п. 1, 583 п. 1, 586) ---

P_AST = dict(category='settlement', area=1000, row=3)       # Астана, 1 000 кв. м, ставка ст. 577 19,30


def test_annual_tax_months_and_switch_enums():
    p = L.Parcel(**P_AST)
    assert L.annual_tax(p, 0.0, 1.0, 1.0, 12) == pytest.approx(19.30 * 1000)
    with pytest.raises(ValueError):
        L.annual_tax(p, 0.0, 1.0, 1.0, 13)                 # ст. 586: не более 12 месяцев
    azs = L.Parcel('settlement', 1000, row=3, use='azs', unused_construction=True)
    assert L.annual_tax(azs, 0.0, 1.0, 1.0, 12, 'B') == pytest.approx(19.30 * 10 * 1000)
    with pytest.raises(ValueError):
        L.annual_tax(azs, 0.0, 1.0, 1.0, 12, 'C')
    d = L.Parcel('defense_agri_use', 10, bonitet=30, unused_agri=True)
    assert L.annual_tax(d, 0.5, 1.0, 1.0, 12, 'A', 'rus', 'B') == pytest.approx(48.25 * 40 * 10)
    with pytest.raises(ValueError):
        L.annual_tax(d, 0.5, 1.0, 1.0, 12, 'A', 'rus', 'C')


def test_annual_tax_582_decision():
    p = L.Parcel(**P_AST)
    # решение +50 % принято в марте 2026: в 2026 не действует (19 300), с 2027 действует (19,30 x 1 000 x 1,5 = 28 950)
    assert L.annual_tax(p, 0.5, decision_date=date(2026, 3, 10), tax_year=2026) == pytest.approx(19_300)
    assert L.annual_tax(p, 0.5, decision_date=date(2026, 3, 10), tax_year=2027) == pytest.approx(28_950)
    # понижение индивидуально для одного плательщика недопустимо: 19 300
    assert L.annual_tax(p, -0.5, individual=True) == pytest.approx(19_300)
    # Р2-6: решение 15.12.2026, налог 2028: А 28 950, Б 19 300
    assert L.annual_tax(p, 0.5, decision_date=date(2026, 12, 15), tax_year=2028) == pytest.approx(28_950)
    assert L.annual_tax(p, 0.5, decision_date=date(2026, 12, 15), tax_year=2028, late_reading='B') == pytest.approx(19_300)


def test_annual_tax_581_local_mult():
    # ст. 581 п. 3 ч. 3: паркинг, решение +50 %: 19,30 x 1,5 x 1 000 = 28 950
    park = L.Parcel('settlement', 1000, row=3, use='parking')
    assert L.annual_tax(park, 0.5) == pytest.approx(19_300)       # общая корректировка ст. 582 п. 1 к паркингу не применяется
    assert L.annual_tax(park, local_581_mult=1.5) == pytest.approx(28_950)
    # ст. 581 п. 1 ч. 3: АЗС, уменьшение на 50 % (множитель 5 вместо 10): 19,30 x 5 x 1 000 = 96 500
    azs = L.Parcel('settlement', 1000, row=3, use='azs')
    assert L.annual_tax(azs, -0.5) == pytest.approx(193_000)
    assert L.annual_tax(azs, local_581_mult=5) == pytest.approx(96_500)


def test_annual_tax_r2_11_reading_576():
    # ст. 578 п. 3: оборона в сельхозпользовании, 10 га, балл 30 (48,25), +50 %: А 723,75; Б 482,5
    d = L.Parcel('defense_agri_use', 10, bonitet=30)
    assert L.annual_tax(d, 0.5) == pytest.approx(48.25 * 10 * 1.5)
    assert L.annual_tax(d, 0.5, reading_576='B') == pytest.approx(48.25 * 10)
    # ст. 578 п. 4: полосы вдоль железных дорог, -50 %: А 241,25; Б 482,5
    r = L.Parcel('rail_forest_belt', 10, bonitet=30)
    assert L.annual_tax(r, -0.5) == pytest.approx(48.25 * 10 * 0.5)
    assert L.annual_tax(r, -0.5, reading_576='B') == pytest.approx(48.25 * 10)
    # ст. 580 п. 1: лесной фонд в сельхозпользовании (передан в постоянное пользование, ст. 570 п. 3 ч. 2), +50 %: А 723,75; Б 482,5
    f = L.Parcel('forest', 10, bonitet=30, protected_use='agri', granted_permanent=True)
    assert L.annual_tax(f, 0.5) == pytest.approx(48.25 * 10 * 1.5)
    assert L.annual_tax(f, 0.5, reading_576='B') == pytest.approx(48.25 * 10)


def test_annual_tax_increased_months():
    # ст. 581 п. 4: предписание вручено с 1 июля: 6 месяцев по 193, 6 месяцев по 19,30: (193 x 6 + 19,30 x 6) / 12 x 1 000 = 106 150
    p = L.Parcel('settlement', 1000, row=3, unused_construction=True)
    assert L.annual_tax(p) == pytest.approx(193_000)
    assert L.annual_tax(p, increased_months=6) == pytest.approx(106_150)


# --- settlement_rate (НК ст. 577 строки 27, 28; Р2-5) ---

def test_settlement_rate_centre_row():
    # А: центр Семей (строка 17, 8,68): 0,85 x 8,68 = 7,378; Б: Усть-Каменогорск (строка 14, 9,65): 0,85 x 9,65 = 8,2025
    assert L.settlement_rate(27, False, 8.68) == pytest.approx(7.378)
    assert L.settlement_rate(27, False, centre_row=17) == pytest.approx(7.378)
    assert L.settlement_rate(27, False, centre_row=14) == pytest.approx(8.2025)
    # строка 28: 0,75 x 9,65 = 7,2375; жильё графа 4: 0,19 без центра
    assert L.settlement_rate(28, False, centre_row=14) == pytest.approx(7.2375)
    assert L.settlement_rate(28, True) == 0.19
    with pytest.raises(ValueError):
        L.settlement_rate(27, False)
    with pytest.raises(ValueError):
        L.settlement_rate(27, False, 8.68, 17)


# --- is_object (НК ст. 573 п. 2, ст. 574) ---

def test_is_object_conserved_and_574():
    # ст. 573 п. 2 пп. 3): консервация по решению Правительства: не объект; по решению собственника: объект
    assert L.is_object(conserved=True) is False
    assert L.is_object(conserved=True, conserved_by_government=False) is True
    # ст. 573 п. 2 пп. 1): земли общего пользования не объект; ст. 574 п. 2: участок под опорами ЛЭП организации энергетики: объект
    assert L.is_object(public_use_settlement_land=True) is False
    assert L.is_object(public_use_settlement_land=True, org_574='energy') is True
    assert L.is_object(public_use_settlement_land=True, org_574='telecom') is True     # ст. 574 п. 4
    with pytest.raises(ValueError):
        L.is_object(org_574='gas')


# --- bonitet_when_unknown, industry_rate (НК ст. 583 п. 7, ст. 578 п. 1; Р2-5) ---

def test_bonitet_when_unknown_own():
    # ст. 583 п. 7: смежные 40 и 60, среднее 50; собственный балл определим (30): смежные не применяются, 30
    assert L.bonitet_when_unknown([40, 60], 'mean') == 50
    assert L.bonitet_when_unknown([40, 60], 'mean', own=30) == 30
    with pytest.raises(ValueError):
        L.bonitet_when_unknown([40, 60], 'avg')
    with pytest.raises(ValueError):
        L.bonitet_when_unknown([], 'mean')


def test_industry_rate_adjacent():
    # ст. 578 п. 1: балл 50: 2 582,34; балл 0: 48,25 (таблица sources/nk/st_0578.txt)
    assert L.industry_rate(50) == pytest.approx(2582.34)
    assert L.industry_rate(0) == pytest.approx(48.25)
    # аэродром без своего балла, смежные 0 и 100: А среднее 50: 2 582,34; Б наименьший 0: 48,25
    assert L.industry_rate(None, [0, 100]) == pytest.approx(2582.34)
    assert L.industry_rate(None, [0, 100], 'min') == pytest.approx(48.25)
    with pytest.raises(ValueError):
        L.industry_rate(None)


# --- condo_split (НК ст. 583 п. 9, ст. 585 п. 3) ---

def test_condo_split_acquired_by_legal():
    # ст. 583 п. 9 пп. 1), 2): 1 000 кв. м, доли 0,5 (физлица), 0,2 (юрлицо-застройщик, жильё), 0,3 (нежилое): графа 4 200, графа 3 300
    r = L.condo_split(1000, 0.5, 0.2, 0.3)
    assert r['housing_col4_m2'] == pytest.approx(200) and r['nonresidential_col3_m2'] == pytest.approx(300)
    # ст. 585 п. 3: юрлицо приобрело квартиру (доля 0,2): графа 4: 0, графа 3: 300 + 200 = 500
    r = L.condo_split(1000, 0.5, 0.2, 0.3, share_housing_acquired_by_legal=0.2)
    assert r['housing_col4_m2'] == pytest.approx(0) and r['nonresidential_col3_m2'] == pytest.approx(500)
    with pytest.raises(ValueError):
        L.condo_split(1000, 0.5, 0.2, 0.3, share_housing_acquired_by_legal=0.3)


# --- payer_in_special_case (НК ст. 571, 572, ст. 67 п. 2) ---

def test_payer_in_special_case_conditions():
    f = L.payer_in_special_case
    # сохранение
    assert f('common', False, False) == 'each_owner_by_share'
    assert f('no_documents', False, False) == 'actual_user'
    assert f('financial_lease', False, False) == 'lessee'
    assert f('trust_state', False, False) == 'manager'
    assert f('pif') == 'management_company'
    # ст. 572 п. 1: документы или соглашение сособственников назначили иначе
    assert f('common', by_documents=True) == 'by_documents_or_agreement'
    # ст. 572 п. 2 пп. 1), 2): основание есть (акт госоргана, сделка): пользователь; самовольное занятие: плательщика по п. 2 нет
    assert f('no_documents', basis='state_act') == 'actual_user' and f('no_documents', basis='transaction') == 'actual_user'
    assert f('no_documents', basis='none') is None
    # ст. 572 п. 3: лизинг участка без объекта недвижимости: по общим правилам (ст. 571)
    assert f('financial_lease', with_real_estate=False) == 'by_general_rules'
    # ст. 67 п. 2: до регистрации права доверительного управления (или договора): по общим правилам
    assert f('trust_state', management_started=False) == 'by_general_rules'
    # ст. 571 п. 1 пп. 1)-3): общая временная возмездная аренда: плательщиков нет
    assert f('common', right='lease') is None
    assert f('common', right='permanent_use') == 'each_owner_by_share'
    # ст. 571 п. 3 пп. 1)-4): КФХ на спецрежиме, госучреждение, лизингополучатель-предприятие исправительного учреждения, религиозное объединение
    assert f('common', person_kind='kfh_regime') is None
    assert f('no_documents', person_kind='state_institution') is None
    assert f('financial_lease', person_kind='prison_enterprise') is None
    assert f('financial_lease', person_kind='prison_enterprise', person_leases_out=True) == 'lessee'     # ст. 571 п. 4
    assert f('common', person_kind='religious') is None
    with pytest.raises(ValueError):
        f('comon')
    with pytest.raises(ValueError):
        f('no_documents', basis='act')
