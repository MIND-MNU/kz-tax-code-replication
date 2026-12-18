"""W1-E: nk/run2.py::is_disabled, transport_category, hh_wave2 по норме (НК ст. 563, 565, 566, 597, 602, 603, 826, 827). МРП 2026 = 4 325.
Ожидаемые числа посчитаны по тексту норм (формула в комментарии)."""
import pytest
from types import SimpleNamespace as N
from nk.run2 import hh_wave2, is_disabled, transport_category

MRP = 4325


def row(**kw):
    d = dict(hh_id=2, car1_engine_cc=0, car1_age_years=0, car2_engine_cc=0, car2_age_years=0, disability_group='', dwelling_value=0, second_property_value=0,
             dwelling_area_m2=0, land_area_ha=0, foreign_eshop_purchases_year=0)
    d.update(kw)
    return N(**d)


CAR = dict(car1_engine_cc=2000, car1_age_years=5)      # НК ст. 565 п. 1, 4: 3 МРП + 7 x 500 = 16 475
FLAT = dict(dwelling_value=30_000_000)                # НК ст. 602 п. 1: 46 600 + 0,5% x 10 000 000 = 96 600


def tr(r, *a, **kw):
    return hh_wave2(r, *a, **kw).get('Транспорт физлица', 0)


def prop(r, *a, **kw):
    return hh_wave2(r, *a, **kw).get('Имущество физлица', 0)


# --- is_disabled, transport_category ---

def test_is_disabled_reading_param_and_enum():
    # Р3.2-9: 'other' при чтении 'parent' (родитель ребёнка с инвалидностью, ст. 597 п. 2 пп. 4)) сам не лицо с инвалидностью
    assert is_disabled(N(disability_group='other'), 'veteran') and not is_disabled(N(disability_group='other'), 'parent')
    assert is_disabled(N(disability_group='inv12')) and not is_disabled(N(disability_group='')) and not is_disabled(N(disability_group=None))
    with pytest.raises(ValueError):
        is_disabled(N(disability_group='inv4'))
    with pytest.raises(ValueError):
        is_disabled(N(disability_group='other'), 'родитель')
    with pytest.raises(ValueError):
        hh_wave2(row(disability_group='inv4', **CAR))


def test_transport_category_basis():
    # НК ст. 563 п. 3 пп. 5): многодетная мать с «Алтын алқа»: '5'; основания нет: None; пп. 6): '6'
    assert transport_category(N(disability_group=None), person_category='large_family_mother') == '5'
    assert transport_category(N(disability_group=None)) is None
    assert transport_category(N(disability_group='other'), person_category='none') is None     # труженик тыла меньше 6 месяцев: основания нет
    assert transport_category(N(disability_group='other'), 'parent') is None
    assert transport_category(N(disability_group='inv12')) == '6'
    with pytest.raises(ValueError):
        transport_category(N(disability_group=None), person_category='mother')


# --- транспорт ---

def test_transport_basis_and_reading():
    assert tr(row(**CAR)) == 16_475
    assert tr(row(**CAR), person_category='large_family_mother') == 0          # ст. 563 п. 3 пп. 5)
    assert tr(row(disability_group='other', **CAR), other_reading='parent') == 16_475   # Р3.2-9 В: льготы по транспорту нет
    assert tr(row(disability_group='other', **CAR)) == 0                       # А (по умолчанию)


def test_transport_owner_change_after_2013():
    # НК ст. 563 п. 4: легковой свыше 4 000 куб. см со сменой собственника после 2013: льгота не применяется, 117 МРП + 7 x 500 = 509 525
    r = row(disability_group='inv12', car1_engine_cc=4500, car1_age_years=5)
    assert tr(r) == 0
    assert tr(r, car_owner_change_after_2013=[True]) == 117 * MRP + 7 * 500


def test_transport_benefit_months():
    # НК ст. 563 п. 6: право с 1 июля: налог за январь-июнь 16 475 x 6 / 12 = 8 237,5; прекращение с 1 июля: то же; с апреля по октябрь: льгота 6 мес., налог 8 237,5
    r = row(disability_group='inv12', **CAR)
    assert tr(r, benefit_months=(7, None)) == pytest.approx(8_237.5)
    assert tr(r, benefit_months=(None, 7)) == pytest.approx(8_237.5)
    assert tr(r, benefit_months=(4, 10)) == pytest.approx(8_237.5)
    assert tr(r) == 0


def test_transport_owned_months():
    # НК ст. 566 п. 3, 4: куплен в июле: 6 месяцев, 16 475 / 12 x 6 = 8 237,5
    assert tr(row(**CAR), car_owned_months=[(7, None)]) == pytest.approx(8_237.5)
    # лицо с инвалидностью, куплен в июле, право весь год: налог 0
    assert tr(row(disability_group='inv12', **CAR), car_owned_months=[(7, None)]) == 0


def test_transport_coef_on_surcharge():
    # Р2-2, НК ст. 565 п. 8: 11 лет; А: (3 x 4 325 + 3 500) x 0,7 = 11 532,5; Б: 3 x 4 325 x 0,7 + 3 500 = 12 582,5
    r = row(car1_engine_cc=2000, car1_age_years=11)
    assert tr(r) == pytest.approx(11_532.5)
    assert tr(r, coef_on_surcharge=False) == pytest.approx(12_582.5)


# --- имущество ---

def test_property_categories():
    lim = 1500 * MRP
    assert prop(row(**FLAT)) == 96_600
    assert prop(row(disability_group='inv12', **FLAT)) == pytest.approx(46_600 + 0.005 * (30_000_000 - lim - 20_000_000))      # 64 162,5 (сохранение)
    assert prop(row(disability_group='other', **FLAT), other_reading='parent') == 96_600                                     # Р3.2-9 В
    # ст. 597 п. 2 пп. 1) герой, пп. 5) многодетная мать: в пределах 1000 МРП: 46 600 + 0,5% x (30 000 000 - 4 325 000 - 20 000 000) = 74 975
    assert prop(row(**FLAT), person_category='hero') == pytest.approx(74_975)
    assert prop(row(**FLAT), person_category='large_family_mother') == pytest.approx(74_975)
    assert prop(row(**FLAT), person_category='orphan') == 0                     # пп. 3): объекты ст. 599 пп. 1) освобождены
    # Р2-14 вариант Б: 96 600 x (1 - 6 487 500 / 30 000 000) = 75 710,25
    assert prop(row(disability_group='inv12', **FLAT), exemption_reading='B') == pytest.approx(75_710.25)
    # ст. 597 п. 3: объект сдан в аренду: предел не применяется, 96 600
    assert prop(row(disability_group='inv12', **FLAT), rented_out=[True]) == 96_600


def test_property_months():
    # НК ст. 603 п. 3: куплена в июле: 96 600 x 6 / 12 = 48 300
    assert prop(row(**FLAT), property_owned_months=(7, None)) == pytest.approx(48_300)
    # НК ст. 603 п. 6: инвалидность с 1 июля: 96 600 x 6/12 + 64 162,5 x 6/12 = 80 381,25
    assert prop(row(disability_group='inv12', **FLAT), benefit_months=(7, None)) == pytest.approx(80_381.25)


def test_property_aggregate_with_exemption():
    # лицо с инвалидностью, два объекта по 300 000 000: совокупно 600 000 000 > 450 000 000, после предела 593 512 500:
    # 2 946 600 + 2% x (593 512 500 - 450 000 000) = 5 816 850 (вариант А Р2-14)
    assert prop(row(disability_group='inv12', dwelling_value=300e6, second_property_value=300e6)) == pytest.approx(5_816_850)


def test_property_aggregate_without_exemption():
    # НК ст. 604 п. 1: без льготы совокупно: 2 946 600 + 2% x 150 000 000 = 5 946 600 (сохранение)
    assert prop(row(dwelling_value=300e6, second_property_value=300e6)) == 5_946_600


# --- земля ---

def test_land_kinds():
    # ст. 597 п. 2 пп. 5): у пенсионера освобождён придомовой; ЛПХ, сад, дача не освобождены: ст. 602 п. 4: 0,2 га = 20 x 20 = 400
    r = row(land_area_ha=0.2)
    assert hh_wave2(r, True).get('Земля при жилье', 0) == 0
    assert hh_wave2(r, True, land_kind='lph_garden_dacha')['Земля при жилье'] == 400
    assert hh_wave2(row(land_area_ha=0.2), person_category='large_family_mother').get('Земля при жилье', 0) == 0
    with pytest.raises(ValueError):
        hh_wave2(r, land_kind='дача')


def test_land_under_dwelling_and_maslikhat():
    # hh 12: Алматы (строка 1). ст. 602 п. 3 пп. 1): 0,2 га придомовой: 1000 x 0,20 + 1000 x 6,00 = 6 200
    r = row(hh_id=12, dwelling_area_m2=50.0, land_area_ha=0.2)
    assert hh_wave2(r)['Земля при жилье'] == 6_200
    # ст. 602 п. 2: 100 кв. м под домом по 0,96: 1000 x 0,20 + 900 x 6,00 + 100 x 0,96 = 5 696
    assert hh_wave2(r, land_under_dwelling_m2=100)['Земля при жилье'] == pytest.approx(5_696)
    # ст. 602 п. 3: маслихат снизил ставку до 0,20: 2000 x 0,20 = 400
    assert hh_wave2(r, yard_above_rate=0.2)['Земля при жилье'] == pytest.approx(400)


def test_land_category_without_area_field():
    # строка без dwelling_area_m2, жильё есть, hh 12 (Алматы): ставки пп. 1): 6 200 (было 400 по пп. 2))
    r = N(hh_id=12, car1_engine_cc=0, car1_age_years=0, car2_engine_cc=0, car2_age_years=0, disability_group='', dwelling_value=30_000_000,
          second_property_value=0, land_area_ha=0.2, foreign_eshop_purchases_year=0)
    assert hh_wave2(r)['Земля при жилье'] == 6_200


# --- НДС с иностранных покупок ---

def test_eshop_vat():
    r = row(foreign_eshop_purchases_year=100_000)
    v = lambda **kw: hh_wave2(r, **kw).get('НДС иностранные покупки', 0)
    assert v() == pytest.approx(16_000)                                # ст. 827 п. 1: 16% x 100 000
    assert v(eshop_reading='B') == pytest.approx(100_000 * 16 / 116)   # Р4.6-1 Б: 13 793,10
    assert v(eshop_seller_registered=False) == 0                       # ст. 826 п. 1
    assert v(eshop_customs_paid_part=100_000) == 0                     # ст. 826 п. 4 пп. 1)
    assert v(eshop_in_eaeu_import=True) == 0                           # ст. 826 п. 4 пп. 2)
    with pytest.raises(ValueError):
        v(eshop_reading='C')
