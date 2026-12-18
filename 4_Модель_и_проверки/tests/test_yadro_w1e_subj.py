"""W1-E: nk/run2.py::subj_wave2 по норме (НК ст. 563, 565, 591, 592, 593, 679). Ожидаемые числа посчитаны по тексту норм, МРП 2026 = 4 325."""
import pytest
from types import SimpleNamespace as N
from nk.run2 import subj_wave2
from nk.transport.tax import Vehicle

MRP = 4325


def row(**kw):
    d = dict(type='too_general_small', vehicles_count=0, vehicles_engine_cc_avg=0, property_book_value=0, payments_to_nonresidents=0, eaeu_import_purchases=0)
    d.update(kw)
    return N(**d)


# --- транспорт (НК ст. 565 п. 1, 4, 8; ст. 563 п. 3 пп. 2)) ---

def test_vehicles_each_by_norm():
    # НК ст. 565 п. 1, п. 4: легковой 1 000 куб. см: 1 МРП = 4 325; легковой 3 000 куб. см: 9 МРП + 7 x (3 000 - 2 500) = 38 925 + 3 500 = 42 425; всего 46 750
    vs = [Vehicle('car', engine_cc=1000, year_made=2021), Vehicle('car', engine_cc=3000, year_made=2021)]
    r = row(vehicles_count=2, vehicles_engine_cc_avg=2000)
    assert subj_wave2(r, vehicles=vs)['Транспорт организации'] == 46_750
    # строка популяции без состава автопарка: прежний расчёт по среднему объёму, 2 x (3 МРП + 7 x 500) = 32 950 (допущение)
    assert subj_wave2(r)['Транспорт организации'] == 32_950


def test_truck_no_surcharge():
    # НК ст. 565 п. 1 строка 2: грузовой до 1 т: 3 МРП = 12 975; надбавка п. 4 только для легковых
    vs = [Vehicle('truck', payload_t=1.0, year_made=2021)]
    assert subj_wave2(row(vehicles_count=1, vehicles_engine_cc_avg=2000), vehicles=vs)['Транспорт организации'] == 12_975


def test_old_car_coef():
    # НК ст. 565 п. 8: свыше 10 до 20 лет 0,7: (3 МРП + 3 500) x 0,7 = 16 475 x 0,7 = 11 532,5
    vs = [Vehicle('car', engine_cc=2000, year_made=2015)]
    assert subj_wave2(row(vehicles_count=1, vehicles_engine_cc_avg=2000), vehicles=vs)['Транспорт организации'] == pytest.approx(11_532.5)


def test_farm_kfh_one_car_exempt():
    # НК ст. 563 п. 3 пп. 2): глава КФХ на спецрежиме: один легковой до 2 500 куб. см не облагается; ИП на общем режиме платит 16 475
    assert subj_wave2(row(type='farm', vehicles_count=1, vehicles_engine_cc_avg=2000)).get('Транспорт организации', 0) == 0
    assert subj_wave2(row(type='ip_general', vehicles_count=1, vehicles_engine_cc_avg=2000))['Транспорт организации'] == 16_475
    # два легковых 2 000: освобождён один, налог 16 475
    assert subj_wave2(row(type='farm', vehicles_count=2, vehicles_engine_cc_avg=2000))['Транспорт организации'] == 16_475
    # НК ст. 563 п. 3 ч. 2: передан в пользование, аренду: пп. 2) не применяется, 16 475
    assert subj_wave2(row(type='farm', vehicles_count=1, vehicles_engine_cc_avg=2000), vehicles_transferred_to_use=True)['Транспорт организации'] == 16_475


# --- имущество (НК ст. 591 п. 3, ст. 592, 593) ---

def test_property_average_annual_value():
    # НК ст. 591 п. 3: 1/13 суммы стоимостей на 1 число 12 месяцев и 1 января следующего года:
    # 100 млн на 6 датах, 60 млн на 7 датах: (600 + 420) / 13 = 78 461 538,46; x 1,5% (ст. 592 п. 1) = 1 176 923,08
    v13 = [100e6] * 6 + [60e6] * 7
    t = subj_wave2(row(property_book_value=100e6), property_values_13=v13)['Имущество организации']
    assert t == pytest.approx(1_176_923.08, abs=0.01)
    # без помесячных данных: одна стоимость (допущение), 100 млн x 1,5% = 1 500 000
    assert subj_wave2(row(property_book_value=100e6))['Имущество организации'] == 1_500_000
    with pytest.raises(ValueError):
        subj_wave2(row(property_book_value=100e6), property_values_13=[1.0] * 12)


def test_social_entrepreneur_half_rate():
    # НК ст. 592 п. 2: субъект социального предпринимательства 0,5%: 10 000 000 x 0,5% = 50 000; без признака 1,5% = 150 000
    assert subj_wave2(row(property_book_value=10e6), social_entrepreneur=True)['Имущество организации'] == 50_000
    assert subj_wave2(row(property_book_value=10e6))['Имущество организации'] == 150_000


def test_farm_nonproduction_share_param():
    # НК ст. 588 п. 3 пп. 1): непроизводственное имущество КФХ облагается: 10 000 000 x 0,5% (ст. 592 п. 2) = 50 000; по умолчанию доля 0
    r = row(type='farm', property_book_value=10e6)
    assert subj_wave2(r, farm_nonproduction_share=1.0)['Имущество организации'] == 50_000
    assert 'Имущество организации' not in subj_wave2(r)
    with pytest.raises(ValueError):
        subj_wave2(r, farm_nonproduction_share=1.5)


def test_agri_producer_reduction():
    # НК ст. 593 п. 1 ч. 2: юрлицо-сельхозпроизводитель уменьшает налог на 70%: 150 000 x 0,3 = 45 000
    assert subj_wave2(row(property_book_value=10e6), agri_producer=True)['Имущество организации'] == pytest.approx(45_000)
    with pytest.raises(ValueError):          # норма говорит о юридических лицах
        subj_wave2(row(type='ip_general', property_book_value=10e6), agri_producer=True)


# --- КПН у источника (НК ст. 679, 682) ---

def test_nonres_source_outside_kz():
    # НК ст. 682 п. 1 пп. 1): 20% с 1 000 000 = 200 000; доход не из источников в РК (ст. 679): налога у источника нет
    r = row(payments_to_nonresidents=1_000_000)
    assert subj_wave2(r)['КПН у источника (нерезиденты)'] == 200_000
    assert subj_wave2(r, nonres_kz_source=False).get('КПН у источника (нерезиденты)', 0) == 0
