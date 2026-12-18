"""Пачка p42: правки nk/transport/tax.py и nk/verify/thresholds.py по карточкам перепроверки (docs/v5/yadro/p42.md).
Ожидаемые числа считаются по норме (МРП 2026 = 4 325)."""
from datetime import date

import pytest

from nk.transport import tax as T

M = 4325


# --- вид средства вне перечня KINDS: is_object, surcharge, excluded_from_person_benefit ---

def test_kind_outside_list_value_error():
    # опечатка в виде: 'легковой' вместо 'car', 'прицеп' вместо 'trailer' (НК ст. 564 п. 1, ст. 565 п. 1, 4, ст. 563 п. 4)
    for bad in ('легковой', 'прицеп', 'Car'):
        with pytest.raises(ValueError):
            T.Vehicle(bad, 5000)
    v = T.Vehicle('car', 2000)
    v.kind = 'легковой'                       # вид испорчен после создания: функции тоже отвергают
    for f in (lambda: T.is_object(v, True), lambda: T.surcharge(v), lambda: T.excluded_from_person_benefit(v, True)):
        with pytest.raises(ValueError):
            f()


def test_kind_valid_behaviour_kept():
    # НК ст. 563 п. 4: легковой свыше 4 000 куб. см со сменой собственника после 2013 года исключён
    assert T.excluded_from_person_benefit(T.Vehicle('car', 5000), True) is True
    assert T.excluded_from_person_benefit(T.Vehicle('car', 4000), True) is False
    # НК ст. 565 п. 4: 2 000 куб. см, нижняя граница градации 1 500: 7 x 500 = 3 500
    assert T.surcharge(T.Vehicle('car', 2000)) == 3500
    # НК ст. 564 п. 1: легковой объект, прицеп не объект
    assert T.is_object(T.Vehicle('car', engine_cc=1600), True) is True
    assert T.is_object(T.Vehicle('trailer'), True) is False


# --- rate_mrp, annual_tax: категория на право управления (НК ст. 565 п. 3) ---

def test_rate_by_license_category():
    # п. 3 пп. 1): категория B легковой: 2 400 куб. см по п. 1 строка 1 6 МРП; категория C грузовой: 1 т по строке 2 3 МРП
    assert T.rate_mrp(T.Vehicle('truck', engine_cc=2400, payload_t=1.0), license_category='B') == 6
    assert T.rate_mrp(T.Vehicle('truck', engine_cc=2400, payload_t=1.0), license_category='C') == 3
    # п. 3 пп. 2): категория C, 4 500 куб. см и 3 т: грузовой 7 МРП (по виду car было бы 117)
    assert T.rate_mrp(T.Vehicle('car', engine_cc=4500, payload_t=3.0), license_category='C') == 7
    assert T.rate_mrp(T.Vehicle('car', engine_cc=4500, payload_t=3.0)) == 117
    # п. 3 пп. 4): микроавтобус на 8 мест категории B: легковой 6 МРП; категории D: автобус до 12 мест 9 МРП
    assert T.rate_mrp(T.Vehicle('bus', engine_cc=2400, seats=8), license_category='B') == 6
    assert T.rate_mrp(T.Vehicle('bus', engine_cc=2400, seats=8), license_category='D1') == 9
    # прежнее поведение без категории
    assert T.rate_mrp(T.Vehicle('truck', engine_cc=2400, payload_t=1.0)) == 3
    with pytest.raises(ValueError):
        T.rate_mrp(T.Vehicle('truck', payload_t=1.0), license_category='В')        # кириллическая В


def test_annual_tax_by_license_category():
    v = T.Vehicle('truck', payload_t=1.5, engine_cc=2900)
    # категория B: легковой 2 900 куб. см: 9 МРП + надбавка 7 x (2 900 - 2 500) = 2 800 (ст. 565 п. 1, 4); год выпуска 2026: коэффициента нет
    assert T.annual_tax(v, 2026, 4325, True, license_category='B') == 9 * 4325 + 7 * 400
    # без категории (вид задаёт вызывающий): грузовой 1,5 т, 5 МРП
    assert T.annual_tax(v, 2026, 4325, True) == 5 * 4325
    assert T.annual_tax(v, 2026, 4325, True, license_category='C') == 5 * 4325


# --- due_dates: перенос с нерабочего дня (НК ст. 64 п. 2), КФХ-физлицо (ст. 569 п. 2, ст. 733 п. 2) ---

def test_due_dates_shift_to_workday():
    # 31.03.2027 среда, 10.04.2031 четверг: переноса нет
    assert T.due_dates(2026, True)['declaration'] == date(2027, 3, 31)
    assert T.due_dates(2030, True)['payment'] == date(2031, 4, 10)
    assert T.due_dates(2030, False)['payment'] == date(2031, 4, 1)
    # 31.03.2029 суббота: декларация в понедельник 02.04.2029 (ст. 64 п. 2)
    assert T.due_dates(2028, True)['declaration'] == date(2029, 4, 2)
    # 10.04.2032 суббота: уплата 12.04.2032; 10.04.2027 суббота: 12.04.2027 (ст. 567 п. 1, ст. 64 п. 2)
    assert T.due_dates(2031, True)['payment'] == date(2032, 4, 12)
    assert T.due_dates(2026, True)['payment'] == date(2027, 4, 12)
    # физлицо: 01.04.2028 суббота: 03.04.2028 (ст. 567 п. 2, ст. 64 п. 2)
    assert T.due_dates(2027, False)['payment'] == date(2028, 4, 3)


def test_due_dates_payment_reading():
    # ст. 567 п. 1 за 2028 год: А от 31.03.2029: 10.04.2029 (вторник); Б от перенесённого 02.04.2029: 12.04.2029
    assert T.due_dates(2028, True)['payment'] == date(2029, 4, 10)
    assert T.due_dates(2028, True, payment_reading='B')['payment'] == date(2029, 4, 12)
    with pytest.raises(ValueError):
        T.due_dates(2028, True, payment_reading='Б')


def test_due_dates_kfh_individual_declaration():
    # ст. 569 п. 2: приложение к декларации КФХ, срок декларации 31 марта (ст. 733 п. 2): 31.03.2027
    d = T.due_dates(2026, False, True)
    assert d['declaration'] == date(2027, 3, 31) and d['payment'] == date(2027, 4, 1) and d['form'] == 'приложение к декларации КФХ'
    assert T.due_dates(2026, False, False)['declaration'] is None


# --- payer (НК ст. 563 п. 1, 3, ст. 67 п. 2) ---

def test_payer_ownership_outside_list():
    assert T.payer('owner', True) == 'owner'
    with pytest.raises(ValueError):
        T.payer('owned', True)


def test_payer_subdivision():
    # ст. 563 п. 1 ч. 2-3: решение 2025 года действует с 1 января 2026 года; решение 2026 года: в 2026 году ещё юрлицо
    assert T.payer('owner', True, year=2026, subdivision_decision_year=2025) == 'subdivision'
    assert T.payer('owner', True, year=2026, subdivision_decision_year=2026) == 'owner'
    # прекращение признания в 2026 году: с 2027 года снова юрлицо
    assert T.payer('owner', True, year=2027, subdivision_decision_year=2025, subdivision_end_year=2026) == 'owner'
    # ч. 4: вновь созданное подразделение 2026 года: со дня создания (по выбору) или с 1 января 2027 года
    assert T.payer('owner', True, year=2026, subdivision_created_year=2026, subdivision_from_creation=True) == 'subdivision'
    assert T.payer('owner', True, year=2026, subdivision_created_year=2026) == 'owner'


def test_payer_exempt_bases():
    # ст. 563 п. 3 пп. 1)-6): не являются плательщиками
    assert T.payer('owner', True, exempt_basis='agri_specialized') == 'none'
    assert T.payer('owner', False, exempt_basis='kfh_regime') == 'none'
    assert T.payer('operational_mgmt', True, exempt_basis='state') == 'none'
    assert T.payer('owner', True, exempt_basis='disabled_ngo') == 'none'
    assert T.payer('owner', False, exempt_basis='p5') == 'none'
    assert T.payer('owner', False, exempt_basis='p6') == 'none'
    # часть вторая п. 3: при аренде пп. 1), 2), 4) не применяются: плательщик собственник; пп. 3) применяется
    assert T.payer('owner', True, exempt_basis='agri_specialized', transferred_to_use=True) == 'owner'
    assert T.payer('operational_mgmt', True, exempt_basis='state', transferred_to_use=True) == 'none'
    with pytest.raises(ValueError):
        T.payer('owner', True, exempt_basis='veteran')
    with pytest.raises(ValueError):
        T.payer('owner', False, exempt_basis='state')


def test_payer_trust_date():
    # ст. 67 п. 2: до даты регистрации права (или договора) управляющий не исполняет обязательство
    assert T.payer('operational_mgmt', True, trust_state=True) == 'manager'
    assert T.payer('operational_mgmt', True, trust_state=True, trust_in_force=False) == 'owner'


# --- org_tax(person='kfh_regime'): спецтехника из перечня у главы КФХ (НК ст. 563 п. 3 пп. 1)) ---

def test_org_tax_kfh_regime_agri_specialized():
    combine = T.Vehicle('tractor', agri_specialized=True)
    # пп. 1): глава и члены КФХ не платят по спецтехнике из перечня, режим не важен: 0 вместо 3 x 4 325 = 12 975
    assert T.org_tax([combine], 2026, 'kfh_regime') == 0
    # ч. 2 п. 3: при аренде пп. 1) не применяется
    assert T.org_tax([combine], 2026, 'kfh_regime', transferred_to_use=True) == 3 * M
    # трактор не из перечня: облагается (пп. 2) тракторы не называет)
    assert T.org_tax([T.Vehicle('tractor')], 2026, 'kfh_regime') == 3 * M
    # спецгрузовик из перечня не занимает норматив грузовых пп. 2): 200 га, два грузовых по 200 кВт 3 т (7 МРП):
    # из перечня освобождён по пп. 1), второй освобождён по нормативу (200 кВт / 200 = 1 единица): налог 0
    spec_truck = T.Vehicle('truck', payload_t=3.0, power_kw=200.0, agri_specialized=True)
    truck = T.Vehicle('truck', payload_t=3.0, power_kw=200.0)
    assert T.org_tax([spec_truck, truck], 2026, 'kfh_regime', arable_ha=200) == 0
    # без спецтехники прежнее: один легковой 2 000 куб. см освобождён
    assert T.org_tax([T.Vehicle('car', engine_cc=2000)], 2026, 'kfh_regime') == 0


# --- person_tax (НК ст. 563 п. 3 пп. 1), 2), 5), 6)) ---

def test_person_tax_tractor_p5():
    tr = [T.Vehicle('tractor')]
    # трактор: автотранспортное средство (ст. 565 п. 1 строка 3), освобождение пп. 5) по одному средству: 0; без льготы 3 x 4 325
    assert T.person_tax(tr, 2026, True, 12, None, 4325, True, False, '5') == 0
    assert T.person_tax(tr, 2026, False, 12, None, 4325, True, False, '5') == 3 * M


def test_person_tax_category_outside_list():
    car = [T.Vehicle('car', engine_cc=1600, year_made=2020)]
    assert T.person_tax(car, 2026, True, 12, None, 4325, True, False, '6') == 0
    with pytest.raises(ValueError):
        T.person_tax(car, 2026, True, 12, None, 4325, True, False, '7')


def test_person_tax_kfh_member_p1():
    spec = [T.Vehicle('tractor', agri_specialized=True)]
    # пп. 1): глава или член КФХ по спецтехнике из перечня не плательщик: 0; без признака 3 x 4 325 = 12 975
    assert T.person_tax(spec, 2026, False, 12, None, 4325, True, False, '5', kfh='member') == 0
    assert T.person_tax(spec, 2026, False, 12, None, 4325, True, False, '5') == 3 * M
    # ч. 2 п. 3: передача в аренду
    assert T.person_tax(spec, 2026, False, 12, None, 4325, True, True, '5', kfh='member') == 3 * M


def test_person_tax_kfh_regime_p2():
    f = lambda vs, **kw: T.person_tax(vs, 2026, False, 12, None, 4325, True, False, '5', kfh='regime', **kw)
    # легковой до 2 500 куб. см: 0 (без признака 3 x 4 325 + 7 x 500 = 16 475)
    assert f([T.Vehicle('car', engine_cc=2000, year_made=2020)]) == 0
    assert T.person_tax([T.Vehicle('car', engine_cc=2000, year_made=2020)], 2026, False, 12, None, 4325, True, False, '5') == 3 * M + 7 * 500
    # легковой свыше 2 500 куб. см не освобождается: 9 x 4 325 + 7 x 500 = 42 425
    assert f([T.Vehicle('car', engine_cc=3000, year_made=2020)]) == 9 * M + 7 * 500
    # пикап 2 800 куб. см: освобождён (без признака 9 x 4 325 + 7 x 300)
    assert f([T.Vehicle('car', engine_cc=2800, year_made=2020, pickup=True)]) == 0
    # грузовой 3 т, 200 кВт (7 МРП): 300 га пашни, норматив 300 кВт = 1,5 единицы, освобождён
    truck = T.Vehicle('truck', payload_t=3.0, power_kw=200.0)
    assert f([truck], arable_ha=300) == 0
    # менее одной единицы (100 га: 100 / 200 = 0,5): освобождается один грузовой с наименьшей мощностью
    assert f([truck], arable_ha=100) == 0
    # два грузовых по 200 кВт, 300 га: 1,5 единицы, округление до 2 (ст. 563 п. 3 пп. 2) ч. 2): оба освобождены; Р2-Б2-2 'B' то же
    assert f([truck, truck], arable_ha=300) == 0
    # 500 га, три грузовых по 200 кВт: 2,5 -> 3 единицы, все освобождены; 440 га: 2,2 единицы, А освобождает 2,2 x 30 275, Б 2 x 30 275
    assert f([truck] * 3, arable_ha=440) == round(3 * 7 * M - 2.2 * 7 * M, 2)
    assert f([truck] * 3, arable_ha=440, truck_reading='B') == 7 * M
    # без признака КФХ: 7 x 4 325
    assert T.person_tax([truck], 2026, False, 12, None, 4325, True, False, '5') == 7 * M


# --- nk/verify/thresholds.py::split_benefit_z3 ---

THR2 = 2 * 10_000 * M        # 86 500 000: 2 x порог НДС (НК ст. 99 п. 4 пп. 2))


def test_split_benefit_default_kept():
    from nk.verify.thresholds import split_benefit_z3
    r = split_benefit_z3()
    assert abs(r['max_saving'] - 0.16 * THR2) < 1e-3 and r['max_at_T_le'] == THR2 and r['beneficial_iff_purchases_below_turnover']   # было: ..._below_half_of_turnover (0,16 x (T - 2P), I11a п. 16)


def test_split_benefit_rates_and_conditions():
    from nk.verify.thresholds import split_benefit_z3
    # ст. 503 п. 2: лекарства 5 % (2026), 10 % (2027); п. 3 периодика 10 %; п. 4 экспорт 0
    assert abs(split_benefit_z3('medical')['max_saving'] - 0.05 * THR2) < 1e-3
    assert abs(split_benefit_z3('medical', 2027)['max_saving'] - 0.10 * THR2) < 1e-3
    assert abs(split_benefit_z3('periodicals')['max_saving'] - 0.10 * THR2) < 1e-3
    assert abs(split_benefit_z3('export')['max_saving']) < 1e-3
    with pytest.raises(ValueError):
        split_benefit_z3('медицина')
    # ст. 502 п. 1: все закупки у неплательщиков НДС: выгода 0,16 x T при любой доле закупок, условие P < T не нужно (было: P < T/2, I11a п. 16)
    assert split_benefit_z3(nonpayer_purchase_share=1.0)['beneficial_iff_purchases_below_turnover'] is False
    # ст. 99 п. 4 пп. 1): необлагаемый оборот 20 000 000 вне порога: граница 106 500 000
    assert split_benefit_z3(exempt_turnover=20_000_000)['max_at_T_le'] == THR2 + 20_000_000
    # ст. 99 п. 3: не подлежит постановке; ст. 101 п. 4: одна сделка сверх порога: экономии нет
    assert split_benefit_z3(can_be_vat_payer=False)['max_saving'] == 0
    assert split_benefit_z3(single_deal_over_threshold=True)['max_saving'] == 0
