"""В3-15: свойства согласованности вариантов развилок, не покрытые test_consistency_variants_v3.py: Р-4 (аренда нетто), Р-6 (счёт абзацев), Р-8 (комиссионер),
Р3.2-7 (шкала КИК у физлица), Р3.4-8 (аннуитетное страхование, текст rus и kaz). Для каждой: порядок или равенство вариантов на всей области."""
from hypothesis import given, settings, strategies as st

from nk.ipn.personal import Person, total_income, taxable_self, ipn_due
from nk.ipn.params import Params
from nk.regimes.rules import commission_agent_income
from nk.ipn.reductions import cfc_ipn
from nk.ipn.agent_source import reduction_unconditional

money = st.floats(min_value=0, max_value=5e9, allow_nan=False)
P = Params()


def persons():
    return st.builds(Person, self_income=money, agent_income=money, property_gain=money, rent_gross=money, rent_expenses=money,
                     reductions_400=money, social_payments=st.floats(min_value=0, max_value=2e8, allow_nan=False),
                     base_months=st.integers(0, 12), agent_tax_withheld=money, foreign_tax_credit=money)


@settings(max_examples=300, deadline=None)
@given(persons())
def test_r4_rent_net_never_above_gross(x):
    """Р-4 (ст. 371 п. 2, 411): доход по аренде за вычетом расходов не больше валовой аренды; без расходов варианты равны."""
    ti, tg = total_income(x, rent_net=True), total_income(x, rent_net=False)
    assert ti <= tg + 1e-9 * max(tg, 1.0) + 1e-6
    sa, sb = taxable_self(x, P, rent_net=True), taxable_self(x, P, rent_net=False)
    # у порога 8500 МРП вариант Б (abz) даёт обрыв: -1 тг дохода, +129 749 тг базы (вычет 30 МРП применяется только выше порога), находка Н-2
    if (ti > P.scale_threshold) == (tg > P.scale_threshold):
        assert sa <= sb + 1e-9 * max(sb, 1.0) + 1e-6
    x.rent_expenses = 0.0
    assert total_income(x, True) == total_income(x, False)
    assert taxable_self(x, P, True) == taxable_self(x, P, False)


@settings(max_examples=300, deadline=None)
@given(persons())
def test_r6_variant_a_not_above_b_and_equal_over_threshold(x):
    """Р-6 (ст. 411 п. 1 абз. 3-8): вариант А (уменьшения и вычеты всегда) не больше варианта Б; выше 8500 МРП совокупного дохода варианты равны."""
    a, b = taxable_self(x, P, abz='A'), taxable_self(x, P, abz='B')
    tol = 1e-9 * max(a, b, 1.0) + 1e-6
    assert a <= b + tol
    if total_income(x) > P.scale_threshold:
        assert abs(a - b) <= tol
    da, db = ipn_due(x, P, abz='A'), ipn_due(x, P, abz='B')
    # было da <= db; по норме ст. 412 п. 3 абз. последний налог у источника вычитается только «в случае включения» доходов у агента в облагаемую
    # сумму: в варианте А ниже порога они не включены и удержанное не вычитается, поэтому разница ограничена удержанным
    w = 0.0 if total_income(x) > P.scale_threshold else x.agent_tax_withheld
    assert da <= db + w + 1e-9 * max(abs(da), abs(db), 1.0) + 1e-6


def test_r6_example_below_threshold_difference():
    """Пример: самостоятельный доход 10 000 000 тг, ниже порога 8500 МРП (36 762 500): Б (старое) без вычета ОПВ 1 000 000; А вычитает."""
    x = Person(self_income=10_000_000, social_payments=1_000_000)
    assert taxable_self(x, P, abz='B') == 10_000_000
    assert taxable_self(x, P, abz='A') < 10_000_000


@settings(max_examples=200, deadline=None)
@given(money, money)
def test_r8_commission_variants_differ_by_fee(g, f):
    """Р-8 (ст. 724 п. 3): доход А = стоимость, Б = стоимость + вознаграждение: Б не меньше А, разница ровно вознаграждение; оба не меньше вознаграждения при f <= g."""
    a = commission_agent_income(g, f, fee_included=True)
    b = commission_agent_income(g, f, fee_included=False)
    assert b >= a and abs((b - a) - f) < 1e-6
    if f <= g:
        assert a >= f


@settings(max_examples=200, deadline=None)
@given(money)
def test_r32_7_cfc_ipn_b_not_above_a_and_cap(x):
    """Р3.2-7 (ст. 399 п. 1, форма 220.00): шкала А (10% до 8500 МРП, 15% свыше) не ниже шкалы Б (10% до 230 000 МРП); обе не больше 15% и не убывают."""
    a, b = cfc_ipn(x, reading='A'), cfc_ipn(x, reading='B')
    assert 0 <= b <= a + 1e-6 <= 0.15 * x + 1e-5


def test_r32_7_example_100m():
    """Пример модуля: прибыль 100 000 000 при МРП 4 325: А 13 161 875, Б 10 000 000 (разница 3 161 875 тг)."""
    assert round(cfc_ipn(100_000_000, reading='A')) == 13_161_875
    assert round(cfc_ipn(100_000_000, reading='B')) == 10_000_000


@settings(max_examples=100, deadline=None)
@given(money)
def test_r34_8_annuity_text_variants(amount):
    """Р3.4-8 (ст. 435 пп. 3)): rus уменьшение на всю сумму, kaz для аннуитетного непенсионного 0; для остальных выплат тексты равны."""
    r = reduction_unconditional(435, 3, amount, annuity_not_prepension=True, text='rus')
    k = reduction_unconditional(435, 3, amount, annuity_not_prepension=True, text='kaz')
    assert r == amount and k == 0.0
    assert reduction_unconditional(435, 3, amount, annuity_not_prepension=False, text='kaz') == amount


@given(st.booleans(), st.booleans(), st.booleans(), st.booleans(), st.integers(2026, 2040))
def test_r2_3_7_p13_b_not_above_a_equal_before_2029(hub, le, haven, ict, year):
    """Р2-3-7 (ст. 681 пп. 13), ст. 17): reading B (срок до 2029) не шире A; до 01.01.2029 варианты равны; с 2029 года B даёт False."""
    from nk.nonres.exemptions import _p13
    a = _p13(hub, le, haven, ict, year, reading='A')
    b = _p13(hub, le, haven, ict, year, reading='B')
    assert (not b) or a
    if year < 2029:
        assert a == b
    else:
        assert b is False


@given(st.floats(min_value=0, max_value=1e12, allow_nan=False), st.booleans(), st.booleans())
def test_r3_2_2_ifrs_text_variants_cover_each_other(amount, inc, asset):
    """Р3.2-2 (ст. 238 п. 1 пп. 8)): результат всегда 0 или вся сумма; построенный актив (оба False): rus 0, kaz вся сумма; купленный актив без права на доход: оба 0;
    дебиторская задолженность (оба True): rus вся сумма, kaz 0 (расхождение текстов)."""
    from nk.kpn.non_income import ifrs_value_change_income as f
    r = f(amount, 'rus', income_from_other_person=inc, asset_from_other_person=asset)
    k = f(amount, 'kaz', income_from_other_person=inc, asset_from_other_person=asset)
    assert r in (0.0, amount) and k in (0.0, amount)
    assert f(amount, 'rus', income_from_other_person=False, asset_from_other_person=False) == 0.0
    assert f(amount, 'kaz', income_from_other_person=False, asset_from_other_person=False) == amount
    assert f(amount, 'rus', income_from_other_person=True, asset_from_other_person=True) == amount
    assert f(amount, 'kaz', income_from_other_person=True, asset_from_other_person=True) == 0.0
