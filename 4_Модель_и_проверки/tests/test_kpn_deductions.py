import pytest
from nk.kpn.deductions import *
A = pytest.approx


def test_representation():
    assert representation_deduction(500000, 30e6) == A(300000)      # 1% x 30 000 000
    assert representation_deduction(100000, 30e6) == A(100000)
    assert representation_deduction(100, 0) == 0


@pytest.mark.parametrize('g,exp', [('I', 10e6), ('II', 25e6), ('III', 40e6), ('IV', 15e6)])
def test_depr_norm(g, exp):
    r = depreciation_group(g, 100e6, 0, 0)
    assert r.depreciation == A(exp) and r.closing_balance == A(100e6 - exp)


def test_depr_additions_and_disposals():
    # (50 000 000 + 30 000 000 - 20 000 000) x 25% = 15 000 000; остаток 45 000 000
    r = depreciation_group('II', 50e6, 30e6, 20e6)
    assert r.depreciation == A(15e6) and r.closing_balance == A(45e6)


def test_depr_norm_capped():
    assert depreciation_group('I', 100e6, 0, 0, norm=0.5).depreciation == A(10e6)
    assert depreciation_group('I', 100e6, 0, 0, norm=0.05).depreciation == A(5e6)


def test_depr_total():
    assert depreciation_total({'I': (100e6, 0, 0), 'III': (10e6, 0, 0)}) == A(14e6)   # 10 000 000 + 4 000 000


def test_charity():
    assert charity_reduction(5e6, 100e6) == A(4e6)                      # 4% (ст. 337 п. 1 пп. 2))
    assert charity_reduction(5e6, 100e6, monitored=True) == A(3e6)      # 3% на мониторинге (пп. 1))
    assert charity_reduction(1e6, 100e6) == A(1e6)
    assert charity_reduction(1e6, -5) == 0


def test_purchase_from_simplified():
    assert purchase_deduction(10e6, 'SIMPL') == 0           # НК ст. 286 пп. 16)
    assert purchase_deduction(10e6, 'GEN') == 10e6


def test_cash_limit():
    assert purchase_deduction(10e6, 'GEN', cash=True) == pytest.approx(1000 * 4325 / 1.16)      # пп. 13), вариант Б: вычет не более 1000 МРП с НДС
    assert purchase_deduction(1e6, 'GEN', cash=True) == 1e6
    assert purchase_deduction(10e6, 'GEN', cash=True, vat_payer_seller=False) == 10e6


def test_after_tax_cost_gap():
    # покупатель на общем режиме, услуга 10 000 000 без НДС: у ИП на общем режиме НДС 16% к зачёту, КПН 20% экономит 2 000 000: чистая стоимость 8 000 000;
    # у ИП на упрощёнке без НДС и без вычета: 10 000 000. Надбавка 25%.
    cost_gen = 10e6 - 0.20 * purchase_deduction(10e6, 'GEN')
    cost_simpl = 10e6 - 0.20 * purchase_deduction(10e6, 'SIMPL')
    assert cost_gen == 8e6 and cost_simpl == 10e6 and cost_simpl / cost_gen == 1.25


def test_cash_over_1000_mrp_vat_inclusive_and_fork_r12():
    """А-44: порог сравнивается с оплатой С НДС; пример аудитора: 5 000 000 с НДС = 4 310 345 без НДС."""
    amt = 5_000_000 / 1.16
    assert purchase_deduction(amt, 'GEN', cash=True) == pytest.approx(1000 * 4325 / 1.16)              # Б: не вычитается превышение
    assert purchase_deduction(amt, 'GEN', cash=True, cash_variant='A') == 0                            # А: не вычитается весь расход
    assert amt - purchase_deduction(amt, 'GEN', cash=True) == pytest.approx(581_897, abs=1)            # превышение 675 000 с НДС без НДС
    below = 4_325_000 / 1.16
    assert purchase_deduction(below, 'GEN', cash=True) == pytest.approx(below)                         # ровно 1000 МРП с НДС: порог не превышен
