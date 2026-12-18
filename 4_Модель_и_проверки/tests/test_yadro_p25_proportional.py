"""Правки ядра, пачка p25: nk/nds/credit_methods.py::proportional_credit (НК ст. 487 п. 2, ст. 488 п. 1, ст. 848 п. 2)."""
import pytest

from nk.nds import credit_methods as C


# --- proportional_credit ---
def test_proportional_credit_lico_st487_p2():
    # НК ст. 488 п. 1 ч. 2: лица ст. 487 п. 2 исключают раздельно учитываемые обороты: 1000 x (60-20)/(100-30) = 571,43;
    # иное лицо: 1000 x 60/100 = 600
    f = C.proportional_credit
    for p in (1, 2, 3, 4, 5, 6, 7):
        assert f(1000, 60, 100, 20, 30, separate_person=p) == pytest.approx((1000 * 40 / 70, 1000 - 1000 * 40 / 70))
    assert f(1000, 60, 100, 20, 30, separate_person=0) == pytest.approx((600, 400))
    with pytest.raises(ValueError):
        f(1000, 60, 100, 20, 30, separate_person=9)


def test_proportional_credit_srok_848():
    # ст. 848 п. 2 пп. 2): пп. 2) ст. 487 п. 2 до 01.01.2028; пп. 3): пп. 7) до 01.01.2029
    f = C.proportional_credit
    assert f(1000, 60, 100, 20, 30, separate_person=2, year=2027) == pytest.approx((1000 * 40 / 70, 1000 - 1000 * 40 / 70))
    assert f(1000, 60, 100, 20, 30, separate_person=2, year=2028) == pytest.approx((600, 400))
    assert f(1000, 60, 100, 20, 30, separate_person=7, year=2029) == pytest.approx((600, 400))
    assert f(1000, 60, 100, 20, 30, separate_person=1, year=2035) == pytest.approx((1000 * 40 / 70, 1000 - 1000 * 40 / 70))


def test_proportional_credit_sohranenie():
    assert C.proportional_credit(160, 60, 100) == pytest.approx((96, 64))
    assert C.proportional_credit(160, 0, 0) == (160, 0)
    assert C.proportional_credit(100, 600, 1000, separate_taxable=200, separate_total=200) == (50.0, 50.0)
