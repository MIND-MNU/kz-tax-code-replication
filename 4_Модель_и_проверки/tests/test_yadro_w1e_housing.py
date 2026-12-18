"""W1-E: nk/run2.py::housing_objects (НК ст. 600 п. 1-10). hh 12: строка 1 таблицы ст. 600 п. 2 (Алматы, Сб 60 000);
К изм.мрп 2026 = 4 325 / 3 932 (ст. 600 п. 7)."""
import pytest
from types import SimpleNamespace as N
from nk.run2 import housing_objects

K = 4325 / 3932
C50 = 60000 * 50 * K          # С = Сб x S x К изм.мрп = 3 299 847,41


def r(**kw):
    d = dict(dwelling_area_m2=50, dwelling_value=20_000_000, second_property_value=0, hh_id=12)
    d.update(kw)
    return N(**d)


def approx(xs):
    return pytest.approx(xs, abs=0.01)


def test_st600_strict_area():
    assert housing_objects(r(), 'st600') == approx([C50])                       # сохранение
    # ст. 600 п. 1: без площади стоимость не определяется: при явном 'st600' ValueError
    with pytest.raises(ValueError):
        housing_objects(r(dwelling_area_m2=0), 'st600')
    with pytest.raises(ValueError):
        housing_objects(N(dwelling_value=20_000_000, second_property_value=0, hh_id=12), 'st600')
    # площадь есть, рыночной стоимости нет: база по формуле, 3 299 847,41
    assert housing_objects(r(dwelling_value=0), 'st600') == approx([C50])
    with pytest.raises(ValueError):
        housing_objects(r(), 'рынок')
    # по умолчанию (base не задан) строка без площади: заданная стоимость (допущение для ручных строк, прежний расчёт)
    assert housing_objects(r(dwelling_area_m2=0)) == [20_000_000]


def test_second_object_area_and_kind():
    # второй объект 40 кв. м: 60 000 x 40 x К = 2 639 877,92
    assert housing_objects(r(second_property_value=20_000_000), 'st600', second_area_m2=40) == approx([C50, 60000 * 40 * K])
    # ст. 600 п. 3: гараж 15% Сб, кладовка 25% Сб; площадь второго 25 (отношение стоимостей 10/20 x 50)
    assert housing_objects(r(second_property_value=10_000_000), 'st600', second_kind='garage_parking') == approx([C50, 60000 * 0.15 * 25 * K])
    assert housing_objects(r(second_property_value=10_000_000), 'st600', second_kind='storage_cold_extension_basement') == approx([C50, 60000 * 0.25 * 25 * K])
    assert housing_objects(r(second_property_value=10_000_000), 'st600') == approx([C50, 60000 * 25 * K])   # сохранение
    with pytest.raises(ValueError):
        housing_objects(r(second_property_value=10_000_000), 'st600', second_kind='гараж')


def test_coefficients():
    # ст. 600 п. 4: дом 1976 года, группа 2 (0,8% в год): износ 40%, К физ 0,6; дом 1946, группа 3: износ 80% > 70%, К физ 0,2
    assert housing_objects(r(), 'st600', k_physical=0.6) == approx([C50 * 0.6])
    assert housing_objects(r(), 'st600', k_physical=0.2) == approx([C50 * 0.2])
    # ст. 600 п. 5: первый этаж 0,95; без водопровода и канализации 0,8
    assert housing_objects(r(), 'st600', k_func=0.95) == approx([C50 * 0.95])
    assert housing_objects(r(), 'st600', k_func=0.8) == approx([C50 * 0.8])
    # ст. 600 п. 6: К зон 1,2; п. 8: К роск 1,5
    assert housing_objects(r(), 'st600', k_zone=1.2) == approx([C50 * 1.2])
    assert housing_objects(r(), 'st600', k_lux=1.5) == approx([C50 * 1.5])
    with pytest.raises(ValueError):
        housing_objects(r(), 'st600', k_lux=1.6)      # ст. 600 п. 8: повышение не более 50%
    # ст. 600 п. 10: общая долевая 1/2: 1 649 923,70
    assert housing_objects(r(), 'st600', share=0.5) == approx([C50 * 0.5])
    # площадь на дату оценки (01.01.2027): 70 кв. м: 4 619 786,37
    assert housing_objects(r(), 'st600', area_m2=70) == approx([60000 * 70 * K])
