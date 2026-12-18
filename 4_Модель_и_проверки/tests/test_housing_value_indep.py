"""В3-17 п. 5: стоимость жилья по НК ст. 600 п. 1, 2, 7, 8 в indep, ручной расчёт и сверка с nk."""
import pytest
from indep.property import housing_value, housing_objects_values
from nk.property.individual import statutory_value


def test_housing_value_hand_calc():
    k = 4325 / 3932
    assert housing_value(100, 1) == pytest.approx(60_000 * 100 * k)    # Алматы
    assert housing_value(50, 24) == pytest.approx(2_700 * 50 * k)      # села
    assert housing_value(100, 4, k_luxury=1.5) == pytest.approx(36_000 * 100 * k * 1.5)


@pytest.mark.parametrize('row', range(1, 25))
def test_housing_value_matches_nk(row):
    assert housing_value(80, row) == pytest.approx(statutory_value(80, row))


def test_second_object_and_no_area():
    a, b = housing_objects_values(100, 10_000_000, 5_000_000, 4)
    assert b == pytest.approx(a / 2)
    assert housing_objects_values(0, 10_000_000, 5_000_000, 4) == [10_000_000, 5_000_000]
