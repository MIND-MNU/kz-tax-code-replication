"""Правки ядра, пачка p28: nk/nds/zero_rate.py::intl_carrier_leg_is_international (НК ст. 468) и ::zero_rate_vat (НК ст. 503, ст. 474).
Ожидаемые значения посчитаны по тексту норм (sources/nk/st_0468.txt, st_0503.txt, st_0474.txt), а не вызовом функции."""
import pytest

from nk.nds.zero_rate import zero_rate_vat


# --- zero_rate_vat, НК ст. 503 п. 4, ст. 474 ---

def test_nepodtverzhdennyi_eksport_po_stavke_p1():
    # НК ст. 503 п. 4 ч. 2: неподтверждённый оборот по нулевой ставке облагается по ставке п. 1 (16 %):
    # экспорт лекарства (ставка товара 5 %) 1 000 000 x 16 % = 160 000, а не 1 000 000 x 5 % = 50 000
    assert zero_rate_vat(1_000_000, True, 0.05) == 0
    assert zero_rate_vat(1_000_000, False, 0.05) == pytest.approx(160_000)


def test_obychnyi_oborot_po_ponizhennoi_stavke():
    # НК ст. 503 п. 2 пп. 1): обычная реализация лекарства (не глава 47): 1 000 000 x 5 % = 50 000
    assert zero_rate_vat(1_000_000, False, 0.05, zero_rate_turnover=False) == pytest.approx(50_000)


def test_osvobozhdenie_474_pp28_lekarstva_i_uslugi():
    # НК ст. 503 п. 2 пп. 1), 2): лекарства и медуслуги пп. 28) ст. 474 освобождены, 5 % к ним не применяется: 0
    assert zero_rate_vat(1_000_000, False, 0.05, zero_rate_turnover=False, exempt_kind=28) == 0
    assert zero_rate_vat(1_000_000, False, 0.05, zero_rate_turnover=False) == pytest.approx(50_000)


def test_osvobozhdenie_474_vse_podpunkty():
    # НК ст. 474: освобождённый оборот налога не даёт (место реализации РК, подпункт действует в году)
    for n in range(1, 49):
        conds = {'periods': [(12, 20, 60, 100)] * 5} if n == 7 else {}   # пп. 7): 12/20 = 60 % >= 51 %, 60/100 >= 51 %, 12 >= 10 человек
        assert zero_rate_vat(1_000_000, False, 0.16, exempt_kind=n, exempt_conds=conds) == 0, n
    assert zero_rate_vat(1_000_000, False, 0.16) == pytest.approx(160_000)
    # вводная часть ст. 474: место реализации не РК: освобождения нет
    assert zero_rate_vat(1_000_000, False, 0.16, exempt_kind=13, exempt_conds={'place_in_kz': False}) == pytest.approx(160_000)
    # пп. 33) действует до 01.01.2029 (ст. 848 п. 2 пп. 3)): в 2029 году оборот облагается, 160 000
    assert zero_rate_vat(1_000_000, False, 0.16, exempt_kind=33, year=2029) == pytest.approx(160_000)
    # пп. 7): лиц с инвалидностью 9 < 10: освобождения нет
    assert zero_rate_vat(1_000_000, False, 0.16, exempt_kind=7, exempt_conds={'periods': [(9, 15, 60, 100)] * 5}) == pytest.approx(160_000)


def test_razvilka_r42v1_cherez_uslovie():
    # Р4.2в-1: лекарство ГОБМП реализует производитель без лицензии. А: освобождения нет, 5 % не применяется: 16 %, 160 000; Б: освобождено, 0
    assert zero_rate_vat(1_000_000, False, 0.16, zero_rate_turnover=False, exempt_kind=28, exempt_conds={'condition_met': False}) == pytest.approx(160_000)
    assert zero_rate_vat(1_000_000, False, 0.16, zero_rate_turnover=False, exempt_kind=28, exempt_conds={'condition_met': True}) == 0


def test_zero_rate_vat_sohranenie():
    assert zero_rate_vat(1000, True) == 0 and zero_rate_vat(1000, False) == pytest.approx(160)
    assert zero_rate_vat(10_000_000, False) == pytest.approx(1_600_000)


def test_obychnye_stavki_p1_p3():
    # строки «совпало» карточки (НК ст. 503 п. 1-3) для обычного оборота: 16 % = 160 000, 5 % = 50 000 (лекарства 2026), 10 % = 100 000 (2027, периодика п. 3)
    for rate, tax in ((0.16, 160_000), (0.05, 50_000), (0.10, 100_000)):
        assert zero_rate_vat(1_000_000, False, rate, zero_rate_turnover=False) == pytest.approx(tax)
    # нулевая ставка подтверждена: 0 при любой ставке товара (ст. 503 п. 4 ч. 1)
    assert zero_rate_vat(1_000_000, True, 0.10) == 0
