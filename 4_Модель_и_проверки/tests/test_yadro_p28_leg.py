"""Правки ядра, пачка p28: nk/nds/zero_rate.py::intl_carrier_leg_is_international (НК ст. 468) и ::zero_rate_vat (НК ст. 503, ст. 474).
Ожидаемые значения посчитаны по тексту норм (sources/nk/st_0468.txt, st_0503.txt, st_0474.txt), а не вызовом функции."""
import pytest

from nk.nds.zero_rate import intl_carrier_leg_is_international as leg


# --- intl_carrier_leg_is_international, НК ст. 468 ---

def test_transit_reading_vne_perechnya():
    # переключатель развилки Р3.5-10 принимает только 'A' и 'B'; опечатка 'b' не должна молча считаться вариантом А
    assert leg(False, False, False, True, 'A') is False
    with pytest.raises(ValueError):
        leg(False, False, False, True, 'b')


def test_p3_napravlenie_perevalki():
    # НК ст. 468 п. 3: железнодорожно-водное сообщение «с перевалкой груза с железнодорожного на водный транспорт»:
    # международная у всех железнодорожных и водных перевозчиков
    assert leg(False, True, True, False, 'A') is True
    # перевалка с водного на железнодорожный: п. 3 не применяется, действует п. 2; перевозчик не «до границы» и не ввозивший: не международная
    assert leg(False, True, True, False, 'A', combo_transshipment='water_to_rail') is False
    assert leg(True, True, False, False, 'A', combo_transshipment='water_to_rail') is True
    with pytest.raises(ValueError):
        leg(False, True, True, combo_transshipment='rail-water')


def test_p1_vid_perevozki_i_dokumenty():
    # НК ст. 468 п. 1 пп. 1)-4) и ч. 2: международная только перевозка одного из видов, оформленная едиными международными документами
    assert leg(True, False, False, False, 'A') is True
    assert leg(True, False, False, False, 'A', intl_transport=False) is False
    # транзит в варианте Б тоже требует, чтобы перевозка была международной по п. 1
    assert leg(False, transit=True, transit_reading='B', intl_transport=False) is False


def test_p4_p5_podtverzhdayushchie_dokumenty():
    # НК ст. 468 п. 4 пп. 1), 2) (п. 5: электронная декларация заменяет документы абзаца восьмого пп. 1)): без документов не международная
    assert leg(True, docs_confirmed=True) is True
    assert leg(True, docs_confirmed=False) is False


def test_leg_sohranenie_povedeniya():
    # строки «совпало»: п. 2 (до границы), п. 3 (сообщение), развилка Р3.5-10
    assert leg(True) is True and leg(False) is False
    assert leg(False, True, True) is True and leg(True, True, False) is False
    assert leg(False, transit=True, transit_reading='A') is False
    assert leg(False, transit=True, transit_reading='B') is True
