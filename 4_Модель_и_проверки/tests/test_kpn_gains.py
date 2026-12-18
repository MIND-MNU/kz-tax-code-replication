from datetime import date
import pytest
from nk.kpn import gains as G


def test_results_and_totals():
    assert G.disposal_result('share', 100, 130) == -30
    assert G.category_total([50, -20]) == (30, 0)
    assert G.category_total([10, -40]) == (0, 30)
    assert G.category_total([]) == (0, 0)


def test_privileged_by_kind():
    r = G.privileged_totals({'a': [10, -4], 'b': [-5]})
    assert r == {'a': (6, 0), 'b': (0, 0)}


def test_fully_deducted_and_ip():
    assert G.fully_deducted_asset_income(700) == 700
    assert G.ip_loss_counted(-50, True) == 0 and G.ip_loss_counted(-50, False) == -50 and G.ip_loss_counted(20, True) == 20


def test_period_and_reduction():
    assert G.gain_period('sale', sale=date(2026, 3, 3)) == date(2026, 3, 3)
    assert G.gain_period('spin_off', separation_balance=date(2026, 8, 1)) == date(2026, 8, 1)
    assert G.reduce_sgd(1000, dividends=100, nonprofit=50) == 850
    assert len(G.NON_AMORTIZABLE) == 8


def test_adjustment_limit():
    assert G.income_adjustment(500, 100) == 100
    assert G.income_adjustment(500, -300) == -300
    assert G.income_adjustment(500, -800) == -500


def test_a64_fork_r16():
    assert G.disposal_result('debt', 900, 1000, debt_reorganization=True) == -100
    assert G.disposal_result('debt', 900, 1000, debt_reorganization=True, reading='A') == 0
    assert G.disposal_result('debt', 1100, 1000, debt_reorganization=True, reading='A') == 100


def test_a63b_costs_and_currency():
    assert G.contribution_cost_cap(10_000_000, 6_000_000) == 6_000_000
    assert G.currency_result_kpn(100_000, 80_000, 520) == (10_400_000, 0.0)
    assert G.currency_result_kpn(70_000, 80_000, 500) == (0.0, 5_000_000)
    assert G.fifo_cost_kpn([(10, 50), (10, 70)], 15) == 85
    assert G.fifo_cost_kpn([(10, 50)], 10, other_costs=20, excluded_costs=5, depreciation=3) == 62
    assert G.fixed_asset_initial_cost_254(100, 10) == 110


def test_a116_ip_loss_sunset():
    assert G.ip_loss_counted(-5_000_000, True, year=2028) == 0
    assert G.ip_loss_counted(-5_000_000, True, year=2029) == -5_000_000


def test_a117_exceptions():
    assert G.fixed_asset_initial_cost_254(3_000_000, 500_000, depreciation=200_000) == 3_300_000
    assert G.fixed_asset_initial_cost_254(3_000_000, 500_000, excluded_costs=100_000, depreciation=200_000) == 3_200_000
    assert G.category_total([100, -300], privileged=[False, True]) == (100, 0)


def test_b10_255_sunset():
    assert G.reduce_sgd(1_000_000_000, improvement_org_income=300_000_000, year=2028) == 700_000_000
    assert G.reduce_sgd(1_000_000_000, improvement_org_income=300_000_000, year=2029) == 1_000_000_000
    assert G.reduce_sgd(1_000_000_000, claim_assignment_income=100_000_000, year=2029) == 1_000_000_000
    assert G.reduce_sgd(1_000_000_000, claim_assignment_income=100_000_000, year=2028) == 900_000_000


def test_k1_6_disposal_result_kind_252():
    """К-1.6. НК ст. 252 п. 1 (sources/nk/st_0252.txt, строки 2, 5): «Результат от выбытия ценных бумаг, кроме долговых ценных бумаг, может иметь
    положительное или отрицательное значение и определяется по каждой операции выбытия за налоговый период в следующем порядке при: ... 3) выбытии в
    результате реорганизации юридического лица путем слияния, присоединения, разделения или выделения – разница между стоимостью ценной бумаги,
    отраженной в передаточном акте или разделительном балансе, и ее первоначальной стоимостью.» П. 2 пп. 3) (строка 9), только для долговых ценных
    бумаг: «положительная разница без учета купона между стоимостью долговой ценной бумаги, отраженной в передаточном акте или разделительном
    балансе, и ее первоначальной стоимостью». Акция: по передаточному акту 800 000, первоначальная стоимость 1 000 000: результат -200 000 при любом
    варианте Р-16; облигация в варианте А: 0. До правки параметр kind не читался, и для акции с признаком debt_reorganization вариант А давал 0."""
    assert G.disposal_result('share', 800_000, 1_000_000, debt_reorganization=True, reading='A') == -200_000
    assert G.disposal_result('share', 800_000, 1_000_000, debt_reorganization=True, reading='B') == -200_000
    for kind in G.DEBT_KINDS:
        assert G.disposal_result(kind, 800_000, 1_000_000, debt_reorganization=True, reading='A') == 0
        assert G.disposal_result(kind, 800_000, 1_000_000, debt_reorganization=True, reading='B') == -200_000
        assert G.disposal_result(kind, 800_000, 1_000_000, reading='A') == -200_000
        assert G.disposal_result(kind, 1_200_000, 1_000_000, debt_reorganization=True, reading='A') == 200_000
    assert G.disposal_result('land', 800_000, 1_000_000, debt_reorganization=True, reading='A') == -200_000        # ст. 254 п. 2: со знаком
