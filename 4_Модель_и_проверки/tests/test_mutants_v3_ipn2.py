"""В3-34 п. 1, 3: закрытие выживших мутантов nk/ipn (gains, income_kinds, other, non_income, reductions, asset_declaration), прогон 06.12.2026.
Остальные выжившие эквивалентны: значения по умолчанию 0.0 -> 0.001 у необязательных сумм, где итог не меняется; константы 30 x 12 = 360 в private_practice_taxable
(min двух равных чисел); стартовое значение сравнения при нулевой разности (relocation_rent_taxable, ровно 30 дней: min(paid, 0) = 0)."""
import pytest
from nk.ipn import gains, income_kinds, other, non_income, reductions, asset_declaration

MRP = 4325.0


def test_full_inclusion_set_exact():
    """НК ст. 374-376, 378-381: виды 3, 4, 5, 7, 8, 9, 10, 16 включаются полностью, остальные нет."""
    for sub in (3, 4, 5, 7, 8, 9, 10, 16):
        assert income_kinds.included_income(sub, 100.0) == 100.0
    for sub in (1, 2, 6, 11, 12, 13, 14, 15, 17):
        with pytest.raises(ValueError):
            income_kinds.included_income(sub, 100.0)


def test_real_estate_cost_area_share_and_special_case():
    """НК ст. 383 п. 3, 4, 8: особый случай пп. 2) берёт fallback и умножает на долю площади; пп. 4) только без документов."""
    assert gains.real_estate_cost(documented=20e6, fallback=35e6, special_case=2) == 35e6
    assert gains.real_estate_cost(documented=20e6, fallback=35e6, special_case=2, area_share=0.5) == 17.5e6
    assert gains.real_estate_cost(documented=20e6, fallback=35e6, special_case=4) == 20e6
    assert gains.real_estate_cost(fallback=35e6, special_case=4, area_share=0.5) == 17.5e6


def test_fifo_cost_partial_lot_after_fraction():
    """НК ст. 387 п. 5-6: ФИФО; остаток проданных штук меньше одной штуки продолжает списание со второго лота."""
    lots = [(10.0, 100.0), (10.0, 200.0)]
    assert gains.fifo_cost(lots, 10.0) == 100.0
    assert gains.fifo_cost(lots, 10.5) == pytest.approx(110.0)


def test_dividends_taxable_signs_and_distribution_stake():
    """НК ст. 411 п. 5: дивиденды у источника плюс самостоятельные минус уменьшение и вычеты агента; ст. 13 п. 4: доля = оплаченный капитал + взносы + увеличение."""
    assert other.dividends_taxable(1000.0, 500.0, 300.0, 200.0) == 1000.0
    assert other.dividends_taxable(100.0, 50.0, 300.0, 200.0) == 0.0
    assert other.distribution_dividend(10e6, 1e6, 'stake', additional_contributions=200_000.0, capital_increase=300_000.0, original_cost=1_500_000.0) == 8_500_000.0   # К-1.10: предел равен сумме, не связывает
    assert other.distribution_dividend(10e6, 1e6, 'stake', additional_contributions=200_000.0, capital_increase=300_000.0, original_cost=1_100_000.0) == 8_900_000.0
    assert other.distribution_dividend(10e6, 1e6, 'shares', extra_paid_capital=500_000.0) == 8_500_000.0


def test_other_property_threshold_exactly_1000_mrp():
    """НК ст. 423 п. 3: другое имущество стоимостью за единицу выше 1000 МРП (4 325 000 тг), ровно 1000 МРП нельзя."""
    assert asset_declaration.other_property_allowed(1000 * MRP, True, False) is False
    assert asset_declaration.other_property_allowed(1000 * MRP + 1, True, False) is True


def test_per_diem_reading_b_exactly_40_days():
    """НК ст. 366 пп. 2), Р2-3-20: при 40 днях ровно освобождение действует и в варианте Б, при 41 дне суточных освобождения нет."""
    paid = 6 * MRP * 40 + 100.0
    assert non_income.per_diem_taxable(paid, 40, reading='B') == pytest.approx(100.0)
    assert non_income.per_diem_taxable(1_000_000.0, 41, reading='B') == 1_000_000.0
    assert non_income.per_diem_taxable(2_000_000.0, 41, reading='A') == pytest.approx(2_000_000.0 - 6 * MRP * 40)


def test_reduction_400_simple_exempt_every_item():
    """НК ст. 400 п. 1 пп. 1)-3), 7)-24: безусловные уменьшения целиком, включая пп. 14) и пп. 15)."""
    for sub in reductions.SIMPLE_EXEMPT:
        assert reductions.reduction_400(sub, 1000.0) == 1000.0
    assert reductions.SIMPLE_EXEMPT == {1, 2, 3} | set(range(7, 25))


def test_cfc_boundaries():
    """НК ст. 399 п. 2 пп. 3), 4): эффективная ставка ровно 10% достаточна; п. 3: У = ФП x Д / ССД, при ССД = 0 и при ФП = 0 уменьшение 0."""
    m = reductions.CFC_EFFECTIVE_RATE_MIN
    assert reductions.cfc_exempt(pe_effective_rate=m) is True
    assert reductions.cfc_exempt(controlled_person_effective_rate=m) is True
    assert reductions.cfc_exempt(pe_effective_rate=m - 0.001) is False
    assert reductions.cfc_reduction_ratio(1.0, 0.5, 1.0) == 0.5
    assert reductions.cfc_reduction_ratio(10.0, 5.0, 0.0) == 0.0
    assert reductions.cfc_reduction_ratio(0.0, 5.0, 10.0) == 0.0
    assert reductions.cfc_taxable_profit(100.0, preferential_jurisdiction=True, share=0.5) == 50.0


def test_social_deduction_full_children_wards_and_defaults():
    """НК ст. 404 п. 1 пп. 1), 3): 5000 МРП за инвалидность 1, 2 группы без детей по умолчанию; 882 МРП за каждого ребёнка с инвалидностью и каждого подопечного."""
    assert reductions.social_deduction_full(inv12=True) == 5000 * 4325
    assert reductions.social_deduction_full(disabled_children_under_18=1, disabled_from_childhood_wards=1) == 2 * 882 * 4325
    assert reductions.social_deduction_full(adopted_under_18=1, foster_children=1) == 2 * 882 * 4325


def test_social_deduction_reading_b_defaults_zero():
    """Р3.6-2, вариант Б: усыновлённые и приёмные считаются только с инвалидностью; без них (по умолчанию 0) вычета нет."""
    assert reductions.social_deduction_full(adoption_reading='B', adopted_under_18=3, foster_children=2) == 0.0
    assert reductions.social_deduction_full(adoption_reading='B', adopted_disabled=1, foster_disabled=1) == 2 * 882 * 4325
