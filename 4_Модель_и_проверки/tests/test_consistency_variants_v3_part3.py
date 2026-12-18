"""В3-15: свойства согласованности вариантов четырёх развилок, у которых не было теста обоих вариантов:
Р3.8-1 (КоАП ст. 278 ч. 1), Р3.7-3 (НК ст. 601, 592), Р3.7-4 (НК ст. 276 п. 4-5, ст. 280 п. 2, ст. 282 п. 2), Р3.1-1 (ОСМС ст. 30 п. 3-3)."""
import pytest
from hypothesis import given, settings, strategies as st

from nk.analysis.sankcii_sochetaniya import fine_278_1, MRP
from nk.analysis.formy import property_rate_individual_business, group_disposal_deduction
from nk.analysis import sroki

amount = st.floats(min_value=1, max_value=1e10, allow_nan=False)


@settings(max_examples=300, deadline=None)
@given(amount, st.sampled_from(['малое', 'среднее']))
def test_r381_variants_cross_at_100_mrp(s, cls):
    """Р3.8-1: малое 20% против 20 МРП, среднее 50% против 50 МРП: оба варианта равны при начисленной сумме 100 МРП; ниже вариант А меньше, выше больше."""
    a, b = fine_278_1(s, cls, 'A'), fine_278_1(s, cls, 'Б')
    tol = 1e-9 * max(a, b) + 1e-6
    if s < 100 * MRP:
        assert a <= b + tol
    else:
        assert a >= b - tol
    assert abs(fine_278_1(100 * MRP, cls, 'A') - fine_278_1(100 * MRP, cls, 'Б')) < 1e-6


@settings(max_examples=100, deadline=None)
@given(amount, st.sampled_from(['физлицо', 'крупное']))
def test_r381_variants_equal_for_individual_and_large(s, cls):
    """Р3.8-1: физлицо (10 МРП) и крупное (80%) названы прямо, варианты равны."""
    assert fine_278_1(s, cls, 'A') == fine_278_1(s, cls, 'Б')


def test_r373_rate_ordering():
    """Р3.7-3: вариант А 0,5% меньше варианта Б 1,5% ровно втрое; неизвестный вариант отвергается."""
    a, b = property_rate_individual_business('A'), property_rate_individual_business('B')
    assert a < b and abs(b / a - 3.0) < 1e-12
    assert property_rate_individual_business() == a
    with pytest.raises(ValueError):
        property_rate_individual_business('C')


@settings(max_examples=300, deadline=None)
@given(st.floats(min_value=1e3, max_value=1e10, allow_nan=False), st.floats(min_value=0, max_value=0.99), st.sampled_from(['II', 'III', 'IV']))
def test_r374_variant_b_never_above_a_and_not_above_balance(start, share, group):
    """Р3.7-4: вариант Б не больше А; в Б вычет не превышает баланс на конец; следующее начало не отрицательно в обоих."""
    price = start * share
    a = group_disposal_deduction(start, price, group, 'A')
    b = group_disposal_deduction(start, price, group, 'B')
    tol = 1e-9 * max(start, 1.0) + 1e-6
    assert b['total_deduction'] <= a['total_deduction'] + tol
    assert b['excess_over_balance'] <= tol
    assert a['next_opening'] >= 0 and b['next_opening'] >= 0
    assert abs(b['total_deduction'] - b['remaining_deduction']) <= tol and b['depreciation'] == 0.0


def test_r311_readings_same_dates_different_norm_text():
    """Р3.1-1: оба прочтения дают одни и те же события и даты (срок ВОСМС в варианте А просто не установлен); различается только ссылка на норму."""
    a, b = sroki.profile_self_employed('A'), sroki.profile_self_employed('B')
    assert [e[0] for e in a] == [e[0] for e in b] and len(a) == len(b) > 0
    with pytest.raises(ValueError):
        sroki.profile_self_employed('C')
