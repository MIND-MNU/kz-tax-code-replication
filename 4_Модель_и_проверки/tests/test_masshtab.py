import numpy as np
from nk.analysis.masshtab import n_households, type_weights, invert_progressive, POP_COUNT, TYPE_COUNT
from nk.property.individual import progressive_tax


def test_households_about_6_6_million():
    assert 6.4e6 < n_households() < 6.9e6
    assert n_households(5) > n_households(6)


def test_type_weights_sum_to_group_counts():
    types = ['ip_simplified'] * 4 + ['ip_general'] * 2 + ['self_employed'] * 3 + ['too_simplified'] + ['too_general_medium'] * 2 + ['too_general_large']
    w = type_weights(types)
    got = {}
    for t, x in zip(types, w):
        got[TYPE_COUNT[t]] = got.get(TYPE_COUNT[t], 0) + x
    assert all(abs(got[g] - POP_COUNT[g]) < 1e-6 for g in got)


def test_invert_progressive():
    for v in (1e6, 3e6, 15e6, 80e6, 200e6, 600e6):
        assert abs(invert_progressive(progressive_tax(v)) - v) < 1.0
