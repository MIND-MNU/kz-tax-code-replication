"""Правки ядра p34: nk/regimes/core.py::farm_income (НК ст. 729), farm_regime_tax (НК ст. 715, 728, 730, 732)."""
from datetime import date

import pytest

from nk.regimes.core import farm_income as f, farm_regime_tax

A = pytest.approx


def test_charity_not_subtracted_from_sales():
    # ст. 729 п. 3 пп. 2): благотворительная помощь исключается только из безвозмездно полученного имущества
    assert f(agri_sales=1_000_000, gratuitous_property=300_000, charity_part=300_000) == A(1_000_000)
    assert f(agri_sales=1_000_000, charity_part=300_000) == A(1_000_000)          # было 700 000


def test_social_support_not_subtracted_from_sales():
    assert f(agri_sales=1_000_000, gratuitous_property=500_000, social_support_received=500_000) == A(1_000_000)
    assert f(agri_sales=1_000_000, social_support_received=500_000) == A(1_000_000)   # было 500 000


def test_kept_behaviour():
    # ст. 729 п. 1, 3: 60 + 20 + 5 + 1 + (4 - 1) - 2 - 3 = 84 млн
    assert f(agri_sales=60e6, processed_sales=20e6, budget_funds=5e6, debt_written_off=1e6, gratuitous_property=4e6,
             charity_part=1e6, excise_part=2e6, adjustments=-3e6) == A(84e6)
    assert f(gratuitous_property=3_000_000, social_support_received=3_000_000) == A(201_725)   # ст. 9 пп. 4): 647 МРП


def test_purpose_and_origin_flags():
    assert f(processed_sales=500_000) == A(500_000) and f(processed_sales=500_000, processed_own=False) == 0   # п. 1
    assert f(budget_funds=200_000) == A(200_000) and f(budget_funds=200_000, budget_funds_for_regime=False) == 0   # п. 1
    assert f(gratuitous_property=300_000) == A(300_000) and f(gratuitous_property=300_000, gratuitous_for_regime=False) == 0   # п. 3 пп. 2)


def test_adjustments():
    # п. 5 ч. 1: возврат товара, проданного за 100 000, корректировка -150 000: уменьшение не глубже 100 000
    assert f(agri_sales=1_000_000, adjustments=-150_000, adjustment_recognized=100_000) == A(900_000)
    assert f(agri_sales=1_000_000, adjustments=-150_000) == A(850_000)
    # п. 5 ч. 4, 5: без первичных документов корректировки нет
    assert f(agri_sales=1_000_000, adjustments=-100_000) == A(900_000)
    assert f(agri_sales=1_000_000, adjustments=-100_000, adjustment_documents=False) == A(1_000_000)


def test_double_counted_once():
    # п. 6: одна субсидия 200 000 и как бюджетные средства, и как безвозмездно полученное: один раз
    assert f(budget_funds=200_000, gratuitous_property=200_000) == A(400_000)
    assert f(budget_funds=200_000, gratuitous_property=200_000, double_counted=200_000) == A(200_000)


def test_farm_regime_tax_kept():
    assert farm_regime_tax(1_000_000) == A(5000)        # ст. 730: 0,5%


def test_farm_regime_tax_subject_and_land():
    # ст. 715 п. 1, ст. 728 п. 1, 2: не КФХ или земля сверх предела: режима нет
    assert farm_regime_tax(1_000_000, is_farm=False) is None
    assert farm_regime_tax(1_000_000, area_by_zone={2: 1000}) == A(5000)
    assert farm_regime_tax(1_000_000, area_by_zone={4: 600}) is None      # 4 зона: предел 500 га
    assert farm_regime_tax(1_000_000, area_by_zone={}) is None            # земли нет


def test_farm_regime_tax_excise():
    # ст. 728 п. 3: выручка от подакцизных (вино собственного производства) в объект не входит
    assert farm_regime_tax(1_000_000, excise_income=1_000_000) == 0


def test_farm_regime_tax_due_732():
    # ст. 732 п. 1: доход января-сентября 800 000 (налог 4 000) не позднее 10.11.2026 (вторник); остальное 1 000 не позднее
    # 10.04.2027 (суббота): перенос на 12.04.2027 (ст. 64 п. 2)
    r = farm_regime_tax(1_000_000, year=2026, income_to_oct=800_000)
    assert r['tax'] == A(5000) and r['tax_to_oct'] == A(4000) and r['tax_after_oct'] == A(1000)
    assert r['due_to_oct'] == date(2026, 11, 10) and r['due_after_oct'] == date(2027, 4, 12)
