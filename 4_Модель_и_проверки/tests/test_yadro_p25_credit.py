"""Правки ядра, пачка p25: nk/nds/credit_methods.py (НК ст. 487, 488, 490, ст. 16 п. 2)."""
import pytest

from nk.nds import credit_methods as C


# --- additional_credit_eligible ---
def test_eligible_p1_pp1_sobstvennoe_proizvodstvo():
    # НК ст. 490 п. 1 пп. 1): только товары собственного производства; перепродажа купленной продукции права не даёт
    assert C.additional_credit_eligible('agri_producer', False, True, False, True, False) is True
    assert C.additional_credit_eligible('agri_producer', False, True, False, True, False, qualifying_turnover=False) is False


def test_eligible_p1_pp2_vid_pererabotki():
    # НК ст. 490 п. 1 пп. 2): вид вне перечня (напитки) права не даёт; общественное питание исключено; шоколад только при соглашении
    f = C.additional_credit_eligible
    assert f('processor_legal_entity', False, True, False, True, False, processing_activity='meat') is True
    assert f('processor_legal_entity', False, True, False, True, False, processing_activity='other') is False
    assert f('processor_legal_entity', False, True, False, True, False, catering=True) is False
    assert f('processor_legal_entity', False, True, False, True, False, processing_activity='chocolate_confectionery') is False
    assert f('processor_legal_entity', False, True, False, True, False, processing_activity='chocolate_confectionery',
             chocolate_agreement=True) is True
    with pytest.raises(ValueError):
        f('processor_legal_entity', processing_activity='napitki')      # опечатка: ValueError из processing_activity_eligible


def test_eligible_p1_pp3_kooperativ():
    # НК ст. 490 п. 1 пп. 3): продукция не своя и не членов, услуги вне перечня или не членам: права нет
    assert C.additional_credit_eligible('agri_cooperative', False, True, False, True, False) is True
    assert C.additional_credit_eligible('agri_cooperative', False, True, False, True, False, qualifying_turnover=False) is False


def test_eligible_r3_9_6_pchelovodstvo():
    # НК ст. 16 п. 2 ч. 2, развилка Р3.9-6: кооператив без земли только перерабатывает и продаёт свой мёд (без пасеки)
    f = C.additional_credit_eligible
    assert f('agri_cooperative', False, True, False, False, True, coop_beekeeping_full=False, beekeeping_reading='A') is False
    assert f('agri_cooperative', False, True, False, False, True, coop_beekeeping_full=False, beekeeping_reading='B') is True
    assert f('agri_cooperative', False, True, False, False, True) is True      # обе части: оба варианта True
    with pytest.raises(ValueError):
        f('agri_cooperative', beekeeping_reading='b')


def test_eligible_sohranenie():
    f = C.additional_credit_eligible
    assert f('agri_producer', True, True, False, True, False) is False      # п. 1 ч. 2 подакцизные
    assert f('processor_legal_entity', False, False, False, True, False) is False      # п. 2
    assert f('agri_producer', False, True, True, True, False) is False      # п. 3
    assert f('processor_legal_entity', False, True, True, True, False) is True      # п. 3 не касается пп. 2)
    assert f('agri_cooperative', False, True, False, False, False) is False      # ст. 16 п. 2
    with pytest.raises(ValueError):
        f('trader')


# --- additional_credit ---
def test_additional_credit_pravo():
    # НК ст. 490 п. 4: (1 000 000 - 300 000) x 80% = 560 000; без права по п. 1-3: 0
    f = C.additional_credit
    assert f(1_000_000, 300_000, 0) == pytest.approx(560_000)
    assert f(1_000_000, 300_000, 0, person='processor_legal_entity') == pytest.approx(560_000)
    assert f(1_000_000, 300_000, 0, person='processor_legal_entity', catering=True) == 0      # п. 1 пп. 2) общественное питание
    assert f(1_000_000, 300_000, 0, person='processor_legal_entity', processing_activity='chocolate_confectionery') == 0      # без соглашения
    assert f(1_000_000, 300_000, 0, excise_goods=True) == 0      # п. 1 ч. 2
    assert f(1_000_000, 300_000, 0, separate_accounting=False) == 0      # п. 2
    assert f(1_000_000, 300_000, 0, person='agri_producer', nonresident_pe_or_foreigner=True) == 0      # п. 3
    with pytest.raises(ValueError):
        f(1_000_000, 300_000, 0, catering=True)      # условие пп. 2) без вида лица


def test_additional_credit_sohranenie():
    assert C.additional_credit(1000, 600, 100) == pytest.approx(240)      # (1000 - 600 - 100) x 80%
    assert C.additional_credit(100, 600, 0) == 0
