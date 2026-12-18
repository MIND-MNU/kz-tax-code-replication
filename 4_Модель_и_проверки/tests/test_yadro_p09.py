"""Правки ядра, пачка p09: государственная пошлина (НК ст. 664, 667, 668), плата за негативное воздействие (ст. 639-642, 358),
плата за пользование земельными участками недропользователями (ст. 623). Ожидаемые числа посчитаны по норме, МРП 4 325 тг."""
from datetime import date

import pytest

from nk.fees.gosposhlina import is_fee_object

MRP = 4325.0


# --- НК ст. 664 п. 1: объекты взимания ---
def test_is_fee_object_switch_values():
    # пп. 5) выдача виз: 'visas' объект; 'visa' опечатка названного вида: ValueError; 'civil_registry' в п. 1 не назван: не объект
    assert is_fee_object('visas') is True
    with pytest.raises(ValueError):
        is_fee_object('visa')
    assert is_fee_object('civil_registry') is False and is_fee_object('other') is False
    # пп. 11) сигнальное оружие изъято; 'Signal' вне перечня: ValueError
    assert is_fee_object('weapon_registration', weapon_kind='signal') is False
    with pytest.raises(ValueError):
        is_fee_object('weapon_registration', weapon_kind='Signal')
    # пп. 8) удостоверение беженца изъято; 'Refugee_card': ValueError
    assert is_fee_object('identity_documents', document='refugee_card') is False
    with pytest.raises(ValueError):
        is_fee_object('identity_documents', document='Refugee_card')
    # пп. 14) знаки на автомобиль после хранения в пределах срока изъяты; 'Car': ValueError
    assert is_fee_object('plates', plate_vehicle='car', plate_stored_within_term=True) is False
    with pytest.raises(ValueError):
        is_fee_object('plates', plate_vehicle='Car', plate_stored_within_term=True)
    # сохранение поведения (строки «совпало»)
    assert is_fee_object('identity_documents', document='passport') is True
    assert is_fee_object('weapon_registration', weapon_kind='pneumatic', muzzle_energy_j=7.5, caliber_mm=4.5) is False
    assert is_fee_object('weapon_registration', weapon_kind='pneumatic', muzzle_energy_j=7.6, caliber_mm=4.5) is True
    assert is_fee_object('plates', plate_vehicle='motorcycle', plate_stored_within_term=True) is True
    assert is_fee_object('notary', document='refugee_card') is True


def test_is_fee_object_constitutional_court():
    # пп. 1) до 01.07.2026: «с подаваемых в Конституционный Суд ... обращений граждан» (редакция до Закона № 308-VIII); после: этих слов нет
    assert is_fee_object('court') is True
    assert is_fee_object('court', constitutional_court_appeal=True, filing_date=date(2026, 6, 30)) is True
    assert is_fee_object('court', constitutional_court_appeal=True, filing_date=date(2026, 7, 1)) is False
    assert is_fee_object('court', constitutional_court_appeal=True) is False


# --- НК ст. 667 п. 1, 2: нотариальные действия и освобождения ---
from nk.fees.gosposhlina_667 import notary_fee, notary_real_estate_fee, notary_vehicle_sale_fee


def test_notary_fee_testament_and_exemptions():
    # п. 2 пп. 1): физлицо освобождено за удостоверение своего завещания (пп. 6) п. 1: 1 МРП): было 4 325, по норме 0
    assert notary_fee('6', False, 1, MRP) == 0
    assert notary_fee('6', True, 1, MRP) == pytest.approx(1 * 4325)
    # пп. 2): государственное учреждение, свидетельство о праве государства на наследство (пп. 7) п. 1, 1 МРП): 0
    assert notary_fee('7', True, 1, MRP) == pytest.approx(4325)
    assert notary_fee('7', True, 1, MRP, exempt={'state_institution': True}) == 0
    # пп. 3): наследство жилища при совместном проживании не менее трёх лет: 0; то же к доверенности пп. 9) не применяется (0,5 МРП)
    kw3 = {'inheritance_kind': 'b', 'lived_with_3y': True, 'still_lives': True}
    assert notary_fee('7', False, 1, MRP, exempt=kw3) == 0
    assert notary_fee('9', False, 1, MRP, exempt=kw3) == pytest.approx(0.5 * 4325)
    # пп. 4) ветераны и лица с инвалидностью: по всем действиям (пп. 9) 0,5 МРП -> 0)
    assert notary_fee('9', False, 1, MRP, exempt={'veteran_or_disabled': True}) == 0
    # пп. 5) кандас, действия по приобретению гражданства (пп. 27) 0,2 МРП -> 0); без связи с гражданством 0,2 x 4 325 = 865
    assert notary_fee('27', False, 1, MRP, exempt={'kandas': True, 'citizenship_action': True}) == 0
    assert notary_fee('27', False, 1, MRP, exempt={'kandas': True}) == pytest.approx(865)
    # пп. 6) многодетная мать: 4 страницы копий 4 x 0,05 x 4 325 = 865 -> 0
    assert notary_fee('16', False, 4, MRP) == pytest.approx(865)
    assert notary_fee('16', False, 4, MRP, exempt={'large_family_mother_honored': True}) == 0
    # пп. 7) под опекой, свидетельство о наследовании; пп. 9) сирота до 18 лет
    assert notary_fee('7', False, 1, MRP, exempt={'under_guardianship': True}) == 0
    assert notary_fee('7', False, 1, MRP, exempt={'orphan': True, 'age': 17}) == 0
    assert notary_fee('7', False, 1, MRP, exempt={'orphan': True, 'age': 18}) == pytest.approx(4325)
    # пп. 8) общество лиц с инвалидностью (юрлицо): прочая доверенность 0,5 МРП -> 0
    assert notary_fee('12', True, 1, MRP, exempt={'disability_society': True}) == 0
    with pytest.raises(ValueError):
        notary_fee('1', exempt={'veteran_or_disabled': True})


def test_notary_real_estate_fee_switches_relatives_exemptions():
    M = 4325
    # Р2-4-18: значение вне ('A', 'B'): ValueError; 'B' при юрлице и ипотеке: 10 МРП
    assert notary_real_estate_fee(100, True, False, True, True, 'B', MRP) == 10 * M
    with pytest.raises(ValueError):
        notary_real_estate_fee(100, True, False, True, True, 'C', MRP)
    # п. 1 пп. 1): бабушка покупает у внука квартиру 100 МРП: по получателю (буквально) 7 МРП, по родству 5 МРП
    assert notary_real_estate_fee(100, recipient_relation='дедушки и бабушки') == 7 * M
    assert notary_real_estate_fee(100, recipient_relation='дедушки и бабушки', relative_reading='kinship') == 5 * M
    assert notary_real_estate_fee(100, recipient_relation='внуки') == 5 * M
    # закрытый перечень: племянник не в перечне, даже если передан relative=True
    assert notary_real_estate_fee(100, relative=True, recipient_relation='иные родственники') == 7 * M
    with pytest.raises(ValueError):
        notary_real_estate_fee(100, recipient_relation='племянник')
    # п. 2: дарение государству (пп. 1)), ветераны и лица с инвалидностью (пп. 4)), многодетная мать (пп. 6)), общество лиц с инвалидностью (пп. 8)): 0
    assert notary_real_estate_fee(100, False, False, True, False, 'A', MRP) == 7 * M
    assert notary_real_estate_fee(100, exempt={'action': 'дарение государству'}) == 0
    assert notary_real_estate_fee(100, False, True, True, False, 'A', MRP, exempt={'veteran_or_disabled': True}) == 0
    assert notary_real_estate_fee(100, False, False, False, False, 'A', MRP, exempt={'large_family_mother_honored': True}) == 0
    assert notary_real_estate_fee(100, True, False, True, False, 'A', MRP, exempt={'disability_society': True}) == 0
    # сохранение: юрлицо 10 МРП, сельская местность родственники 0,5 МРП
    assert notary_real_estate_fee(100, True) == 10 * M and notary_real_estate_fee(500, urban=False, relative=True) == 0.5 * M


def test_notary_vehicle_sale_fee_exemptions():
    M = 4325
    assert notary_vehicle_sale_fee(False, False, MRP) == 5 * M
    assert notary_vehicle_sale_fee(False, False, MRP, exempt={'veteran_or_disabled': True}) == 0                # п. 2 пп. 4)
    assert notary_vehicle_sale_fee(False, True, MRP, exempt={'large_family_mother_honored': True}) == 0         # пп. 6)
    assert notary_vehicle_sale_fee(True, False, MRP, exempt={'disability_society': True}) == 0                  # пп. 8)
    assert notary_vehicle_sale_fee(True, False, MRP) == 7 * M


from nk.fees.gosposhlina_667 import court_exempt


def test_court_exempt_reading_and_in_force():
    kw = dict(applies=True, disabled_share=0.1, own_interests=True, is_association=True)
    # Р2-4-24: вариант А при объединении: освобождено; 'a' строчная вне перечня: ValueError
    assert court_exempt(18, date(2026, 12, 5), False, pp18_reading='A', **kw) is True
    with pytest.raises(ValueError):
        court_exempt(18, date(2026, 12, 5), False, pp18_reading='a', **kw)
    # НК ст. 848 п. 1: Кодекс с 01.01.2026; на 31.12.2025 освобождения по ст. 668 нет
    assert court_exempt(1, date(2026, 1, 1), False, applies=True) is True
    assert court_exempt(1, date(2025, 12, 31), False, applies=True) is False
    # сохранение: пп. 32) до 01.01.2030
    assert court_exempt(32, today=date(2029, 12, 31), applies=True) and not court_exempt(32, today=date(2030, 1, 1), applies=True)


# --- НК ст. 638-640: плата за негативное воздействие ---
from nk.fees import plata_eco as E


def test_eco_fee_norm_cep_date_landfill_nuclear_bap_kind():
    # ст. 638: объект в пределах норматива: факт 120 т, норматив 100 т: 100 x 20 x 4 325 = 8 650 000; без норматива 120 x 20 x 4 325 = 10 380 000
    assert E.fee('air', '1', 120, 2026, 1) == 10_380_000
    assert E.fee('air', '1', 120, 2026, 1, norm=100) == 8_650_000
    assert E.fee('air', '1', 120, 2026, 1, norm=150) == 10_380_000
    # ст. 640 п. 2 «со дня его выдачи»: 50 т до выдачи разрешения: 50 x 20 x 4 325 = 4 325 000
    assert E.fee('air', '1', 100, 2026, 1, has_cep=True) == 0
    assert E.fee('air', '1', 100, 2026, 1, has_cep=True, amount_before_cep=50) == 4_325_000
    # ст. 640 п. 11: разрешение отозвано, перечень 50, иной плательщик: 100 x 20 x 4 325 x 2 = 17 300 000
    assert E.fee('air', '1', 100, 2026, 1, False, True, has_cep=True, cep_loss_case='revoked') == 17_300_000
    # ст. 640 п. 3 пп. 1): оператор полигона по объекту перечня 50 «иной плательщик»: 10 x 0,38 x 4 325 x 2 = 32 870; вне перечня (пп. 2)) 0,2: 3 287
    assert E.fee('waste', '1.2.1', 10, 2026, 1, False, True, 'landfill') == 32_870
    assert E.fee('waste', '1.2.1', 10, 2026, 1, False, False, 'landfill') == 3_287
    # ст. 640 п. 7: отходы ядерных испытаний в зоне ядерной безопасности: 0; иначе 10 x 0,76 x 4 325 = 32 870
    assert E.fee('waste', '1.2.6.1', 10, 2026, 1) == 32_870
    assert E.fee('waste', '1.2.6.1', 10, 2026, 1, nuclear_zone_operator=True) == 0
    # Р2-2-4: 1 т бенз(а)пирена: А (за кг) 1 000 x 996,6 x 4 325 = 4 310 295 000; Б (за тонну) 996,6 x 4 325 = 4 310 295
    assert E.fee('air', '16', 1, 2026, 1, bap_unit='kg') == 4_310_295_000
    assert E.fee('air', '16', 1, 2026, 1, bap_unit='t') == 4_310_295
    # ст. 640 п. 3: вид плательщика вне ('monopoly', 'landfill', 'other'): ValueError
    with pytest.raises(ValueError):
        E.fee('air', '1', 100, 2026, 1, True, True, 'monopolia')


def test_eco_rate_mrp_bap_unit():
    assert E.rate_mrp('p2', '16') == 996.6                     # число из текста без единицы (как прежде)
    assert E.rate_mrp('p2', '16', 'kg') == pytest.approx(996_600)   # Р2-2-4 А: 996,6 МРП за кг = 996 600 за тонну
    assert E.rate_mrp('p2', '16', 't') == 996.6                # Б: за тонну
    assert E.rate_mrp('p2', '4', 'kg') == 3986                 # прочие строки за тонну
    with pytest.raises(ValueError):
        E.rate_mrp('p2', '16', 'g')


def test_eco_coefficient_cep_and_switches():
    # ст. 640 п. 2: пункты 2-5, 7-13 ст. 639; п. 6 (передвижные) не назван: 1
    assert E.coefficient(2026, 1, True, 'other', 'p2', None, True) == 0.0
    assert E.coefficient(2026, 1, True, 'other', 'p6', None, True) == 1.0
    # «со дня его выдачи»: объём до выдачи без коэффициента 0 (I категория вне перечня 50, иной плательщик: 1)
    assert E.coefficient(2026, 1, False, 'other', 'p2', None, True, before_cep_issue=True) == 1.0
    # ст. 640 п. 11 ч. 1: показатель достигнут менее чем на 30%: коэффициент п. 3 (монополия перечня 50, п. 4 ст. 639: 0,6)
    assert E.coefficient(2026, 1, True, 'monopoly', 'p4', None, True, cep_loss_case='milestone', milestone_reduction=0.29) == 0.6
    assert E.coefficient(2026, 1, True, 'monopoly', 'p4', None, True, cep_loss_case='milestone', milestone_reduction=0.30) == 0.0
    # ч. 2: программа завершена, нормативы по 30% маркерных веществ и менее: по недостигнутым п. 3 (прочие I, монополия, п. 9: 0,43)
    assert E.coefficient(2027, 1, False, 'monopoly', 'p9', None, True, cep_loss_case='program_end', markers_share_achieved=0.30) == 0.43
    # ч. 3, 4: отзыв: по всем видам п. 3 (иной плательщик перечня 50, п. 2: 2); при 70% и более по достигнутым веществам 0
    assert E.coefficient(2026, 1, True, 'other', 'p2', None, True, cep_loss_case='revoked', markers_share_achieved=0.69) == 2.0
    assert E.coefficient(2026, 1, True, 'other', 'p2', None, True, cep_loss_case='revoked', markers_share_achieved=0.70, substance_achieved=True) == 0.0
    assert E.coefficient(2026, 1, True, 'other', 'p2', None, True, cep_loss_case='revoked', markers_share_achieved=0.70) == 2.0
    # ст. 640 п. 3 пп. 1): монополия не при оказании коммунальных услуг: иной плательщик, к п. 4 ст. 639 коэффициента нет: 1
    assert E.coefficient(2026, 1, True, 'monopoly', 'p4') == 0.6
    assert E.coefficient(2026, 1, True, 'monopoly', 'p4', regulated_activity=False) == 1.0
    # пп. 2): 0,2 только за ТБО физлиц по месту жительства; ил очистных и ТБО юрлиц: 1
    assert E.coefficient(2026, 1, False, 'landfill', 'p12', '1.2.1') == 0.2
    assert E.coefficient(2026, 1, False, 'landfill', 'p12', '1.2.1', household_msw=False) == 1.0
    # переключатели вне перечня
    with pytest.raises(ValueError):
        E.coefficient(2026, 1, True, 'monopolly', 'p4')
    with pytest.raises(ValueError):
        E.coefficient(2029, 1, True, 'monopoly', 'p12', '1.2.4', False, 'b')
    with pytest.raises(ValueError):
        E.coefficient(2026, 1, True, 'monopoly', 'p99')
    assert E.coefficient(2029, 1, True, 'monopoly', 'p12', '1.2.4', False, 'B') == 1.0


def test_eco_tax_period_358():
    assert E.tax_period() == 'ст. 358'
    # ст. 358 п. 1: календарный год
    assert E.tax_period(2026) == (date(2026, 1, 1), date(2026, 12, 31), 0)
    # п. 2: создано (госрегистрация) 10.04.2026: с 10.04.2026 по 31.12.2026
    assert E.tax_period(2026, created=date(2026, 4, 10)) == (date(2026, 4, 10), date(2026, 12, 31), 0)
    # п. 3: ликвидация завершена 15.09.2026: с 01.01.2026 по 15.09.2026
    assert E.tax_period(2026, liquidated=date(2026, 9, 15)) == (date(2026, 1, 1), date(2026, 9, 15), 0)
    # п. 4: создано и ликвидировано в одном году
    assert E.tax_period(2026, created=date(2026, 4, 10), liquidated=date(2026, 9, 15)) == (date(2026, 4, 10), date(2026, 9, 15), 0)
    # п. 5: три месяца исключительно на упрощённой декларации исключаются
    assert E.tax_period(2026, simplified_months=3) == (date(2026, 1, 1), date(2026, 12, 31), 3)


def test_eco_declaration_deadline_transfer_and_switches():
    # ст. 642 п. 2: 15 число второго месяца после квартала; I квартал 2026: 15.05.2026 (пятница)
    assert E.declaration_deadline(2026, 1, 500) == date(2026, 5, 15)
    # III квартал 2026: 15.11.2026 воскресенье, по ст. 64 п. 2 ч. 2 понедельник 16.11.2026; без переноса (Р2-4-21 А) 15.11.2026
    assert E.declaration_deadline(2026, 3, 500) == date(2026, 11, 16)
    assert E.declaration_deadline(2026, 3, 500, reading_2421='A') == date(2026, 11, 15)
    # IV квартал 2026: 15.02.2027 (понедельник)
    assert E.declaration_deadline(2026, 4, 500) == date(2027, 2, 15)
    with pytest.raises(ValueError):
        E.declaration_deadline(2026, 5, 500)
    # ст. 642 п. 3: до 100 МРП: 20 марта (20.03.2026 пятница); boundary вне ('A', 'B'): ValueError
    assert E.declaration_deadline(2026, 1, 100, None, 'A') == date(2026, 3, 20)
    with pytest.raises(ValueError):
        E.declaration_deadline(2026, 1, 100, None, 'C')


# --- НК ст. 623: сроки уплаты платы за участки недр по лицензии ---
from nk.fees.plata_land import subsoil_pay_dates


def test_subsoil_pay_dates_p4_transfer_quarter():
    # п. 2: на 1 февраля известно об истечении в периоде: до 25 февраля (25.02.2026 среда)
    assert subsoil_pay_dates(True, True, 3, 2026) == [date(2026, 2, 25)]
    # п. 4: действовала на 1 января, прекращена в III квартале, на 1 февраля не было известно: 25 число второго месяца IV квартала: 25.11.2026 (среда)
    assert subsoil_pay_dates(True, False, 3, 2026) == [date(2026, 11, 25)]
    # ст. 64 п. 2 ч. 2: 25.02.2029 воскресенье: понедельник 26.02.2029; без переноса (Р2-4-21 А) 25.02.2029
    assert subsoil_pay_dates(True, False, None, 2026) == [date(2026, 2, 25)]
    assert subsoil_pay_dates(True, False, None, 2029) == [date(2029, 2, 26)]
    assert subsoil_pay_dates(True, False, None, 2029, reading_2421='A') == [date(2029, 2, 25)]
    # квартал вне 1..4: ValueError
    assert subsoil_pay_dates(False, True, 3, 2026) == [date(2026, 11, 25)]
    for q in (0, 5):
        with pytest.raises(ValueError):
            subsoil_pay_dates(False, True, q, 2026)
