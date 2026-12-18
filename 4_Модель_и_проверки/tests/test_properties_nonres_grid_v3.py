"""В3-12 (запуск 35, исполнитель 7): сетки свойств для нерезидента-физлица (НК ст. 692 п. 1, 3, ставка ст. 682 п. 1 пп. 8))
и для НДС электронной торговли (НК ст. 826 п. 4, ставка 16% по ст. 826-827 через vat_amount)."""
import pytest

from nk.nonres.individuals import source_tax_individual
from nk.ecom.foreign_vat import vat_excluded, vat_amount

MRP = 4325
STEP = 10 * MRP
GRID = [i * STEP for i in range(0, 2001)]          # 0-20 000 МРП, шаг 10 МРП
THRESHOLD = 8500 * MRP


def test_source_tax_art692_p3_nonneg_nondecreasing():
    t = [source_tax_individual(x, 'art692_p3') for x in GRID]
    assert min(t) >= 0
    assert all(b >= a - 1e-9 for a, b in zip(t, t[1:]))


def test_source_tax_art692_p3_no_break_at_8500_mrp():
    """НК ст. 692 п. 3 (порог 8 500 МРП): налог до порога 10%, сверх 15% сверх порога; обрыва у порога нет (скачок не больше 0,01 тг)."""
    left = source_tax_individual(THRESHOLD - 0.01, 'art692_p3')
    right = source_tax_individual(THRESHOLD + 0.01, 'art692_p3')
    assert abs(right - left) <= 0.01 + 0.2 * 0.02
    assert source_tax_individual(THRESHOLD, 'art692_p3') == pytest.approx(0.1 * THRESHOLD)


def test_source_tax_art692_p3_marginal_rate_15_above_threshold():
    for x in GRID:
        if x >= THRESHOLD:
            d = source_tax_individual(x + STEP, 'art692_p3') - source_tax_individual(x, 'art692_p3')
            assert d == pytest.approx(0.15 * STEP, abs=0.01), (x, d)


def test_source_tax_below_threshold_is_10_percent():
    for x in GRID:
        if x < THRESHOLD:
            assert source_tax_individual(x, 'art692_p3') == pytest.approx(0.1 * x, abs=0.01), x


def test_ecom_vat_base_between_zero_and_sale_and_vat_16_percent():
    """НК ст. 826 п. 4: облагаемая база не отрицательна и не больше стоимости продажи; НДС = 16% базы (2026)."""
    for v in (0.0, 1000.0, 1e6, 3.7e8):
        base = vat_excluded(v)
        assert 0 <= base <= v
        assert vat_amount(base) == pytest.approx(0.16 * base)
    assert all(vat_amount(b) >= vat_amount(a) for a, b in zip((0, 1000, 1e6), (1000, 1e6, 2e6)))
