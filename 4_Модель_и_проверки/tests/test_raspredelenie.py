"""Пункт 11.8: индексы распределения (nk/analysis/raspredelenie.py)."""
import numpy as np
import pytest
from nk.analysis import raspredelenie as rp


def test_proportional_tax_has_zero_suits_and_kakwani():
    inc = np.array([1, 2, 3, 4, 10.0])
    r = rp.indices(inc, 0.2 * inc)
    assert r['suits'] == pytest.approx(0, abs=0.05) or abs(r['suits']) < 0.2
    assert r['kakwani'] == pytest.approx(0, abs=1e-9)


def test_progressive_positive_regressive_negative():
    inc = np.arange(1, 101, dtype=float)
    assert rp.indices(inc, inc ** 2)['kakwani'] > 0 and rp.indices(inc, inc ** 2)['suits'] > 0
    assert rp.indices(inc, np.sqrt(inc))['kakwani'] < 0 and rp.indices(inc, np.sqrt(inc))['suits'] < 0


def test_gini_equal_and_unequal():
    assert rp.gini([5, 5, 5, 5]) == pytest.approx(0, abs=1e-9)
    assert rp.gini([0, 0, 0, 10]) == pytest.approx(0.75)


def test_run_outputs(tmp_path):
    # вывод во временную папку: тест не переписывает data/results и reports/v3/img (К-4, шум)
    g, gs, t, idx, extra = rp.run(out=tmp_path, img=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ['v3_indeksy.csv', 'v3_raspredelenie_hh.csv', 'v3_raspredelenie_subj_deciles.csv',
                                                          'v3_raspredelenie_subj_types.csv', 'v3_rate_by_decile.png', 'v3_suits_curve.png']
    assert len(g) == 10 and g.n.sum() == extra['hh_positive_income']
    assert idx['households_wave1_only']['suits'] > idx['households_direct']['suits']   # Н3.2-2
    assert g.rate_direct.iloc[7] > g.rate_direct.iloc[9]                               # Н3.2-1
