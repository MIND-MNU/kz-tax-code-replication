"""Пачка p29: nk/nonres/source_income.py (НК ст. 679 п. 1 пп. 8)-10), 27), 28), sources/nk/st_0679.txt)."""
from datetime import date
import pytest
from nk.nonres import source_income as s


def test_claim_income_buyer_rezident():
    # пп. 9) «для нерезидента, приобретающего право требования»: 1 000 000 - 700 000 = 300 000; приобретатель-резидент: 0
    assert s.claim_income_buyer(1_000_000, 0, 700_000, False, 0, True) == 300_000
    assert s.claim_income_buyer(1_000_000, 0, 700_000, False, 0, True, buyer_is_nonresident=False) == 0
    assert s.claim_income_buyer(1_000_000, 900_000, 700_000, True, 0, True, buyer_is_nonresident=False) == 0


def test_material_benefit_yurlico():
    # пп. 27), 28): «доход физического лица – нерезидента»
    assert s.material_benefit_income('списание_долга', 1_000_000, True, True) == 1_000_000
    assert s.material_benefit_income('списание_долга', 1_000_000, True, True, recipient_individual=False) == 0


def test_material_benefit_pp28_razvilka():
    # буква пп. 28): деятельность в РК не требуется (А); по ст. 693 «от деятельности в Республике Казахстан» (Б): 0
    assert s.material_benefit_income('списание_долга', 1_000_000, False, True) == 1_000_000
    assert s.material_benefit_income('списание_долга', 1_000_000, False, False) == 1_000_000
    assert s.material_benefit_income('списание_долга', 1_000_000, False, False, pp28_reading='B') == 0
    with pytest.raises(ValueError):
        s.material_benefit_income('списание_долга', 1_000_000, False, False, pp28_reading='Б')


def test_buyer_bank_rezident():
    # пп. 10): 1 000 000 - 700 000 = 300 000; покупатель-резидент: 0
    assert s.claim_assignment_income_buyer_bank(1_000_000, 700_000, 0, True) == 300_000
    assert s.claim_assignment_income_buyer_bank(1_000_000, 700_000, 0, True, buyer_is_nonresident=False) == 0


def test_assignor_rezident_i_fizlico():
    # пп. 8): 1 200 000 - 1 000 000 = 200 000; цедент-резидент 0; цессионарий физлицо-нерезидент 0
    assert s.claim_assignment_income_assignor(1_200_000, 1_000_000, 0.0, True) == 200_000
    assert s.claim_assignment_income_assignor(1_200_000, 1_000_000, 0.0, True, assignor_is_nonresident=False) == 0
    assert s.claim_assignment_income_assignor(1_200_000, 1_000_000, 0.0, True, assignee_nonresident_individual=True) == 0


def test_buyer_pp9():
    f = s.claim_assignment_income_buyer
    assert f(1_000_000, 700_000, 0.0, True) == 300_000
    assert f(1_000_000, 700_000, 0.0, True, buyer_is_nonresident=False) == 0
    # абзац о ранее признанной разнице внутри пп. 10): для пп. 9) вся разница на дату уступки 300 000 (вариант Б: 200 000)
    assert f(1_000_000, 700_000, 100_000.0, True) == 300_000
    assert f(1_000_000, 700_000, 100_000.0, True, recognized_reading='B') == 200_000
    with pytest.raises(ValueError):
        f(1_000_000, 700_000, 0.0, True, recognized_reading='Б')
    # период: по дате уступки
    assert f(1_000_000, 700_000, 0.0, True, assignment_date=date(2026, 11, 5)) == (300_000, 2026)
