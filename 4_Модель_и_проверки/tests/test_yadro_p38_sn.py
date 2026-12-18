"""Правки ядра p38: nk/social/sn.py (НК ст. 555-558, ст. 429). Ожидаемое считается по норме, МРП 2026 = 4 325 тг."""
from datetime import date

import pytest

from nk.ipn.params import Params
from nk.social.sn import is_payer, object_employer, sn_employer, sn_ip

MRP = 4325


# --- object_employer ---

def test_object_min_object_switch_value_error():
    # НК ст. 556 п. 3, развилка Р-19: только 'A' и 'B'
    assert object_employer(65_000, 6_500, 1_300, 0.0, 0.0, False, Params(), 'A') == 57_200   # 65 000 > 14 x 4 325 = 60 550
    with pytest.raises(ValueError):
        object_employer(65_000, 6_500, 1_300, 0.0, 0.0, False, Params(), 'C')


def test_object_keeps_old_behaviour():
    # НК ст. 556 п. 1, п. 2 пп. 1), 2): 400 000 - 40 000 - 8 000 = 352 000
    assert object_employer(400_000, 40_000, 8_000) == 352_000
    assert object_employer(400_000, 40_000, 8_000, 100_000) == 252_000
    # п. 3: 20 000 - 2 000 - 400 = 17 600 <= 60 550: объект 60 550
    assert object_employer(20_000, 2_000, 400) == 14 * MRP


def test_object_nonresident_679():
    # НК ст. 556 п. 1 пп. 1): в объекте доходы по ст. 679 п. 1 пп. 23), 25)-27); трудовой иммигрант пп. 24) не назван
    assert object_employer(400_000, 0.0, 0.0, nonresident_679_sub=23) == 400_000
    assert object_employer(400_000, 0.0, 0.0, nonresident_679_sub=24) == 0
    with pytest.raises(ValueError):
        object_employer(400_000, 0.0, 0.0, nonresident_679_sub=22)


def test_object_ip_private_practice():
    # НК ст. 556 п. 1 абз. последний: п. 1 не распространяется на ИП и ЧП (объект п. 4)
    assert object_employer(400_000, 40_000, 8_000, ip_or_private_practice=True) == 0


def test_object_429_sub2_not_excluded():
    # НК ст. 556 п. 2 пп. 3) абз. 2: доходы ст. 429 пп. 2) из объекта не исключаются: 400 000 - 40 000 - 8 000 = 352 000
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=2) == 352_000
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=1) == 252_000


def test_object_429_sub3_astana_hub():
    # абз. 3: «Астана Хаб» только у работников не граждан РК; ст. 429 пп. 3) до 01.01.2029 (ст. 848 п. 2 пп. 3))
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=3) == 252_000
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=3, employee_citizen_rk=True) == 352_000
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=3, year=2029) == 352_000


def test_object_429_sub4_application():
    # НК ст. 429 пп. 4) ч. 2: только при заявлении и копиях документов
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=4) == 252_000
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=4, application_429_4=False) == 352_000


def test_object_429_sub8_cap_and_contract():
    # НК ст. 429 пп. 8): в пределах 12 МРП = 51 900; 352 000 - 51 900 = 300 100
    assert object_employer(400_000, 40_000, 8_000, 51_900, exempt_429_sub=8) == 300_100
    assert object_employer(400_000, 40_000, 8_000, 100_000, exempt_429_sub=8) == 300_100
    # ч. 2: без условия договора или акта работодателя уменьшения нет: 352 000 - 0
    assert object_employer(400_000, 40_000, 8_000, 50_000, exempt_429_sub=8) == 302_000
    assert object_employer(400_000, 40_000, 8_000, 50_000, exempt_429_sub=8, contract_429_8=False) == 352_000


# --- sn_ip ---

def test_sn_ip_farm_mixed_activity():
    # НК ст. 557 п. 4, ст. 558 п. 2 пп. 2): 0,6 + 2 x 0,3 = 1,2 МРП = 5 190
    assert sn_ip(2, True, True, False) == pytest.approx(5_190)
    # один работник в сельхоздеятельности, один в торговле: 0,6 + 0,3 + 1 = 1,9 МРП = 8 217,5
    assert sn_ip(1, True, True, False, employees_other_activity=1) == pytest.approx(8_217.5)
    # допущение farm_self_other: ещё 2 МРП за себя: 3,9 МРП = 16 867,5
    assert sn_ip(1, True, True, False, employees_other_activity=1, farm_self_other=True) == pytest.approx(16_867.5)


def test_sn_ip_special_regime():
    # НК ст. 557 п. 3: 2 + 1 = 3 МРП = 12 975; ст. 555 п. 2 пп. 1): на спецрежиме не плательщик
    assert sn_ip(1, True, False, False) == 12_975
    assert sn_ip(1, True, False, False, kind='simplified_regime') == 0
    assert sn_ip(1, True, False, False, kind='self_employed_regime') == 0
    assert sn_ip(1, True, False, False, kind='farm_regime') == 0
    assert sn_ip(1, True, False, False, kind='private_practice') == 12_975
    with pytest.raises(ValueError):
        sn_ip(1, kind='legal_resident')


# --- is_payer ---

def test_is_payer_switch_values():
    assert is_payer('farm_regime', 'B', False, 'general') is True       # НК ст. 728 п. 6 пп. 2)
    assert is_payer('farm_regime', 'A', False, 'general') is False      # НК ст. 555 п. 2 пп. 1)
    with pytest.raises(ValueError):
        is_payer('farm_regime', 'B', False, 'патент')
    with pytest.raises(ValueError):
        is_payer('farm_regime', 'C', False, 'general')


def test_is_payer_structural_unit_conditions():
    # НК ст. 555 п. 3: решение юрлица и одновременно обе обязанности
    d = date(2026, 2, 15)
    assert is_payer('structural_unit', unit_decision_date=d, unit_pays_sn_own=True, unit_ipn_agent=True) is True
    assert is_payer('structural_unit') is False
    assert is_payer('structural_unit', unit_decision_date=d, unit_pays_sn_own=False, unit_ipn_agent=True) is False
    assert is_payer('structural_unit', unit_decision_date=d, unit_pays_sn_own=True, unit_ipn_agent=False) is False


def test_is_payer_structural_unit_dates():
    kw = dict(unit_decision_date=date(2026, 2, 15), unit_pays_sn_own=True, unit_ipn_agent=True)
    # ч. 2: с начала квартала, следующего за кварталом решения: 01.04.2026
    assert is_payer('structural_unit', on_date=date(2026, 3, 31), **kw) is False
    assert is_payer('structural_unit', on_date=date(2026, 4, 1), **kw) is True
    # отмена 10.11.2026 действует с 01.01.2027
    assert is_payer('structural_unit', on_date=date(2026, 12, 31), unit_revocation_date=date(2026, 11, 10), **kw) is True
    assert is_payer('structural_unit', on_date=date(2027, 1, 1), unit_revocation_date=date(2026, 11, 10), **kw) is False
    # ч. 3: вновь созданное 10.05.2026: со дня создания или с 01.07.2026
    new = dict(kw, unit_created=date(2026, 5, 10))
    assert is_payer('structural_unit', on_date=date(2026, 5, 10), new_unit_from_creation=True, **new) is True
    assert is_payer('structural_unit', on_date=date(2026, 5, 10), **new) is False
    assert is_payer('structural_unit', on_date=date(2026, 7, 1), **new) is True


def test_is_payer_old_behaviour():
    assert is_payer('legal_resident', 'A', True, 'general') is True
    assert is_payer('simplified_regime') is False


# --- sn_employer ---

def test_sn_employer_payer_kind():
    # юрлицо: 6 % от 264 000 = 15 840 (ст. 557 п. 1)
    assert sn_employer(264_000) == pytest.approx(15_840)
    assert sn_employer(264_000, True) == pytest.approx(4_752)
    # ИП с одним работником: ст. 558 п. 2, ст. 557 п. 3: 2 + 1 МРП = 12 975
    assert sn_employer(264_000, payer='ip', employees_with_income=1) == 3 * MRP
    # КФХ по сельхоздеятельности: ст. 557 п. 4: 0,6 + 0,3 МРП = 3 892,5 (было payer='ip': agri включал ставки КФХ у любого ИП;
    # по ст. 558 п. 2 пп. 1) только КФХ, I11a: payer='kfh')
    assert sn_employer(264_000, True, payer='kfh', employees_with_income=1) == pytest.approx((0.6 + 0.3) * MRP)
    # ЧП без работников: 2 МРП = 8 650
    assert sn_employer(500_000, payer='private_practice') == 2 * MRP
    with pytest.raises(ValueError):
        sn_employer(500_000, payer='too')
