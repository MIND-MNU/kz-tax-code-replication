"""Правки ядра, пачка p25: nk/nds/exempt_list.py::intl_transport_service_exempt (НК ст. 475, ст. 468 п. 2)."""
import pytest

from nk.nds import exempt_list as E


# --- intl_transport_service_exempt ---
def test_intl_pp5_aeroportovskaya_deyatelnost():
    # НК ст. 475 п. 1 пп. 5): только товары, работы, услуги в составе аэропортовской деятельности
    assert E.intl_transport_service_exempt(5, True, True, True, True) is True
    assert E.intl_transport_service_exempt(5, True, True, True, True, airport_activity_part=False) is False
    assert E.intl_transport_service_exempt(1, True, airport_activity_part=False) is True      # только к пп. 5)


def test_intl_p2_operator_v_perevozochnom_dokumente():
    # НК ст. 475 п. 2: оператор, не указанный в перевозочном документе, услуг оператора вагонов не оказывает
    assert E.intl_transport_service_exempt(4, True, True, True, True) is True
    assert E.intl_transport_service_exempt(4, True, True, True, True, operator_named_in_transport_doc=False) is False


def test_intl_r3_5_10_sredniy_perevozchik_tranzita():
    # НК ст. 468 п. 2, развилка Р3.5-10: погрузка транзитного груза на участке среднего перевозчика
    f = E.intl_transport_service_exempt
    assert f(1, True, True, False, False, transit_middle_carrier=True, transit_reading='B') is True
    assert f(1, True, True, False, False, transit_middle_carrier=True, transit_reading='A') is False
    assert f(1, True, True, False, False, transit_middle_carrier=True) is False      # по умолчанию 'A'
    with pytest.raises(ValueError):
        f(1, True, transit_reading='b')


def test_intl_sohranenie():
    f = E.intl_transport_service_exempt
    assert f(1, True, True, False, False) is True
    assert f(1, False) is False and f(1, True, place_in_kz=False) is False
    assert f(2, True, eaeu_border_crossing=False) is False and f(4, True, wagon_complex=False) is False
    with pytest.raises(ValueError):
        f(9, True)
