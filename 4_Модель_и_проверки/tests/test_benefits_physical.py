"""В3-7: льготы физлиц в популяции: НК ст. 563 п. 3 пп. 6), п. 5; ст. 597 п. 2 пп. 2), 5); ст. 404; Соцкодекс ст. 248 п. 3 пп. 2), п. 6."""
import collections
import pytest
from nk import total
from nk.run2 import hh_wave2, is_disabled, lonely_pensioner_hh_ids
from indep.property import transport_tax_person, property_tax_person_exempt, property_tax_person
from indep.employee import employee_year

Row = collections.namedtuple('Row', 'disability_group car1_engine_cc car1_age_years car2_engine_cc car2_age_years dwelling_value second_property_value land_area_ha foreign_eshop_purchases_year')


def row(dis, **kw):
    d = dict(disability_group=dis, car1_engine_cc=2000, car1_age_years=5, car2_engine_cc=0, car2_age_years=0, dwelling_value=30_000_000, second_property_value=0, land_area_ha=0.0, foreign_eshop_purchases_year=0)
    d.update(kw)
    return Row(**d)


def test_disabled_transport_one_car_exempt():
    t0 = hh_wave2(row(None))['Транспорт физлица']
    t1 = hh_wave2(row('inv3'))['Транспорт физлица']
    assert t0 > 0 and t1 == 0                       # единственный автомобиль не облагается
    two = row('other', car2_engine_cc=3000, car2_age_years=3)
    assert hh_wave2(two)['Транспорт физлица'] == pytest.approx(hh_wave2(row(None, car2_engine_cc=3000, car2_age_years=3))['Транспорт физлица'] - max(
        transport_tax_person([('car', 2000.0, 5)]), transport_tax_person([('car', 3000.0, 3)])))   # п. 5: с наибольшим налогом


def test_disabled_property_limit_1500_mrp():
    a = hh_wave2(row(None))['Имущество физлица']
    b = hh_wave2(row('inv12'))['Имущество физлица']
    assert b < a and b == pytest.approx(property_tax_person_exempt([30_000_000], 1500))
    assert b == pytest.approx(property_tax_person(30_000_000 - 1500 * 4325))


def test_lonely_pensioner_limit_1000_mrp():
    a = hh_wave2(row(None))['Имущество физлица']
    b = hh_wave2(row(None), lonely_pensioner=True)['Имущество физлица']
    assert b == pytest.approx(property_tax_person(30_000_000 - 1000 * 4325)) and b < a
    assert is_disabled(row('other')) and not is_disabled(row(None)) and not is_disabled(row(''))


def test_yard_exempt_for_disabled():
    r = row('inv3', land_area_ha=0.3)
    assert 'Земля при жилье' not in hh_wave2(r) and 'Земля при жилье' in hh_wave2(row(None, land_area_ha=0.3))


def test_worker_social_deduction_and_opv_exemption_two_ways():
    inc = 2_500_000
    plain = total.worker(inc)['taxes']
    d = total.worker(inc, disability='inv12', osms_exempt_disabled=False)['taxes']   # В3-17 п. 9: освобождение ОСМС отдельно (tests/test_osms_disability.py)
    # было: разница ровно 10% x 5000 МРП = 2 162 500; по норме ВОСМС у лица с инвалидностью не исчисляется (закон об ОСМС ст. 28 п. 7 пп. 1),
    # ст. 26 п. 1 пп. 12)), withhold_year освобождает его по social_group='inv12' и при osms_exempt_disabled=False (переключатель total.worker
    # до правки nk/total.py на ВОСМС работника не действует): вычет ВОСМС 34 000 x 12 пропадает, 2 162 500 - 40 800 = 2 121 700
    # I11a (docs/v5/yadro/i11a.md раздел 3): было 2 121 700 (False не снимал освобождение ВОСМС у inv12); теперь osms_exempt_disabled=False значит «как без
    # освобождения ОСМС» для всех групп: ВОСМС исчисляется и вычитается (НК ст. 402), разница ровно вычет 10% x 5000 МРП = 2 162 500
    assert plain['ИПН'] - d['ИПН'] == pytest.approx(0.1 * 5000 * 4325)
    # с освобождением ОСМС по норме (по умолчанию), как indep osms_exempt=True ниже (было osms_exempt_disabled=False, совпадало только из-за смешанного режима)
    ind = total.worker(inc, disability='inv12', disability12_indefinite=True)['taxes']
    assert ind['ОПВ'] == 0 and ind['ОПВР'] == 0 and ind['ИПН'] > d['ИПН']   # без ОПВ вычетов меньше, ИПН выше
    # I2: на стороне indep освобождение от ВОСМС по закону об ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12) «лица с инвалидностью»
    t = employee_year([inc] * 12, social_deduction_mrp=5000, opv_exempt=True, opvr_exempt=True, osms_exempt=True)
    assert t['ipn'] == pytest.approx(ind['ИПН']) and t['opv'] == 0 and t['opvr'] == 0


def test_property_gain_term_art841():
    """Г3-9: продажа жилья в 2026 году: регистрация до 01.01.2026 достаточно одного года (ст. 841 пп. 1)), после два года (ст. 382 п. 5)."""
    from nk.run import property_gain_taxable
    assert property_gain_taxable(0.5) and property_gain_taxable(0.9)
    assert not property_gain_taxable(1.0) and not property_gain_taxable(1.5) and not property_gain_taxable(3)
