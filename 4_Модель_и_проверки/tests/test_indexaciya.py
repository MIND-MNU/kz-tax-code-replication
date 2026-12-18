from nk.analysis.indexaciya import housing_paths, worker_rates
from nk.property.individual import progressive_tax


def test_full_indexation_keeps_worker_rate():
    r = worker_rates(300_000, 0.09, 0.09)
    assert max(r) - min(r) < 1e-4


def test_reading_A_value_does_not_accumulate():
    h = housing_paths(15e6, 0.09)
    assert abs(h.value_A.iloc[1] - h.value_A.iloc[5]) < 1e-6
    assert abs(h.value_B.iloc[5] / 15e6 - 1.09 ** 5) < 1e-9


def test_reading_B_creeps_above_mrp_growth():
    h = housing_paths(15e6, 0.09)
    assert h.tax_B.iloc[5] / h.tax_B.iloc[0] > 1.09 ** 5
    assert h.tax_B.iloc[0] == progressive_tax(15e6)


def test_lagging_mrp_raises_low_wage_rate():
    r = worker_rates(150_000, 0.09, 0.04)
    assert r[5] > r[0]
