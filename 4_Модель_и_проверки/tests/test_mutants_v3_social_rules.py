"""В3-34: выжившие мутанты nk/social/rules.py (полный прогон 07.12.2026: 142 места, выжили 11).
Закрыты 5 неэквивалентных; 6 эквивалентны: умолчание года 2026 -> 2027 в so_subject, opv_exempt, opvr_exempt, oppv_exempt
(пенсионный возраст женщины 61 год и в 2026, и в 2027, Соцкодекс ст. 207 п. 1), нижняя граница max(year, 2023) (2023 и 2024 дают 61), умолчание abroad_extra в diplomat_income_base (аргумент в расчёте не участвует)."""
import pytest
from nk.social.rules import pension_age, so_gph, diplomat_income_base


@pytest.mark.parametrize('year,age', [(2022, 61.0), (2023, 61.0), (2024, 61.0), (2025, 61.0), (2026, 61.0), (2027, 61.0),
                                      (2028, 61.5), (2029, 62.0), (2030, 62.5), (2031, 63.0), (2040, 63.0)])
def test_pension_age_zhenshchiny_po_godam_ст207_п1(year, age):
    """Соцкодекс ст. 207 п. 1: женщины 61 год до 2027 включительно, затем +0,5 в год до 63 с 2031."""
    assert pension_age('f', year) == age


@pytest.mark.parametrize('year', [2023, 2024, 2030, 2040])
def test_pension_age_muzhchiny_63_ст207_п1(year):
    assert pension_age('m', year) == 63.0


def test_so_gph_bez_umenshenij_po_umolchaniyu_ст245_п3():
    """Соцкодекс ст. 245 п. 3: доход 200 000, ОПВ 20 000, без уменьшений: объект 180 000, СО 5% = 9 000 точно."""
    assert so_gph(200_000, 20_000) == pytest.approx(9_000, abs=1e-9)


def test_diplomat_bez_dopolnitelnyh_po_umolchaniyu_ОСМС_ст29():
    """ОСМС ст. 29 п. 1 ч. 2: база равна начисленному в РК тенге, начисленное за границей в неё не входит."""
    assert diplomat_income_base(500_000) == 500_000
    assert diplomat_income_base(500_000, 300_000) == 500_000
