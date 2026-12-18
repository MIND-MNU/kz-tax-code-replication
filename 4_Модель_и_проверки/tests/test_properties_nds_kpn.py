"""Свойства (Hypothesis), пункт 7.13: модули НДС, КПН, единого платежа, зачёта, резидентства. Нарушения закреплены явными тестами и идут в docs/nahodki.md."""
from datetime import date, timedelta
import pytest
from hypothesis import given, settings, strategies as st
from nk.nds.core import vat_period, credit_allowed
from nk.nds.credit_methods import proportional_credit, separate_accounting_credit, additional_credit
from nk.nds.invoice import invoice_deadline, MONTHLY_KINDS
from nk.nds.payment import vat_accrued, vat_to_pay, declaration_window, payment_due, tax_period
from nk.regimes.core import unified_payment, farm_income, farm_regime_tax
from nk.kpn.rates import bank_kpn, kpn_by_activity
from nk.kpn.payment import foreign_tax_credit
from nk.kpn.losses import compensate_same_kind
from nk.residency import days_in_kz_12_months, permanent_stay, individual_resident
from nk.ipn.gains import gain_on_sale, fifo_cost, derivative_gain

money = st.floats(min_value=0, max_value=1e12, allow_nan=False)
dates = st.dates(min_value=date(2026, 1, 1), max_value=date(2030, 12, 31))


@given(money, money)
def test_vat_accrued_monotone(a, b):
    lo, hi = sorted((a, b))
    assert vat_accrued(turnover_taxable=lo) <= vat_accrued(turnover_taxable=hi) + 1e-9 * hi + 1e-6
    assert vat_accrued(turnover_taxable=hi) - vat_accrued(turnover_taxable=lo) <= 0.16 * (hi - lo) + 1e-9 * hi + 1e-6      # предельная ставка 16%


@given(money, money, money)
def test_vat_to_pay_decreasing_in_credit(acc, c1, c2):
    lo, hi = sorted((c1, c2))
    assert vat_to_pay(acc, hi) <= vat_to_pay(acc, lo) + 1e-6


@given(st.floats(min_value=-1e9, max_value=1e9), money, money)
def test_proportional_credit_split(credit, taxable, exempt):
    allowed, not_allowed = proportional_credit(credit, taxable, taxable + exempt)
    assert allowed + not_allowed == pytest.approx(credit, abs=1e-3, rel=1e-9)
    if credit >= 0 and taxable + exempt > 0:
        assert -1e-6 <= allowed <= credit + 1e-6


@given(money, money, money, money, money)
def test_separate_accounting_conserves(a, b, c, taxable, exempt):
    r, nr = separate_accounting_credit(a, b, c, taxable, taxable + exempt)
    assert r + nr == pytest.approx(a + b + c, abs=1e-3, rel=1e-9)


@given(money, money, money)
def test_additional_credit_bounds(acc, rz, prev):
    d = additional_credit(acc, rz, prev)
    assert 0 <= d <= 0.8 * acc + 1e-6


@given(st.floats(min_value=0, max_value=1e9), st.floats(min_value=0, max_value=1e9), st.floats(min_value=0, max_value=1e9))
def test_core_credit_between_zero_and_credit(credit, taxable, exempt):
    r = credit_allowed(credit, taxable, exempt)
    assert -1e-6 <= r <= credit + 1e-6


@given(st.sampled_from(sorted(MONTHLY_KINDS) + ['regular', 'export', 'media', 'additional', 'on_request', 'additional_successor']), dates)
def test_invoice_deadline_after_turnover(kind, d):
    assert invoice_deadline(kind, d) >= d
    assert invoice_deadline(kind, d) - d <= timedelta(days=181)


@given(dates, dates)
def test_invoice_monthly_deadline_monotone(a, b):
    lo, hi = sorted((a, b))
    assert invoice_deadline('utilities', lo) <= invoice_deadline('utilities', hi)


@given(st.integers(2026, 2035), st.integers(1, 4))
def test_vat_dates_order(y, q):
    start, end = declaration_window((y, q))
    assert start < end <= payment_due((y, q))
    assert tax_period(start) == (y, q) or tax_period(start)[0] in (y, y + 1)


@given(st.floats(min_value=0, max_value=1e10))
def test_unified_payment_variant_order(g):
    a, b, c = (unified_payment(g, variant=v)['total'] for v in 'ABC')
    # было: c <= b при любом доходе; по норме вариант В берёт и нижний предел ОПВР 1 МЗП (Соцкодекс ст. 251 п. 2 ч. 2): ниже 1 МЗП В может быть больше Б
    assert b <= a + 1e-6
    if g >= 85000:
        assert c <= b + 1e-6                            # потолки составляющих только уменьшают платёж
    assert a == pytest.approx(0.248 * g, rel=1e-9, abs=1e-6)


@given(st.floats(min_value=0, max_value=1e10), st.floats(min_value=0, max_value=1e8))
def test_unified_payment_monotone_all_variants(g, d):
    for v in 'ABC':
        t1, t2 = unified_payment(g, variant=v)['total'], unified_payment(g + d, variant=v)['total']
        assert t1 <= t2 + 1e-6
        # было: прирост не больше 24,8% прироста дохода и в варианте В; по норме (Соцкодекс ст. 251 п. 2 ч. 2) ОПВР в В от дохода не ниже 1 МЗП:
        # от нулевого дохода к доходу ниже 1 МЗП прирост больше; ограничение прироста проверяется для В от 1 МЗП
        if v != 'C' or g >= 85000:
            assert t2 - t1 <= 0.248 * d + 1e-6


@given(st.floats(min_value=-1e9, max_value=1e10), st.floats(min_value=-1e9, max_value=1e10))
def test_farm_income_nonneg_and_tax_rate(a, adj):
    inc = farm_income(agri_sales=a, adjustments=adj)
    assert inc >= 0 and 0 <= farm_regime_tax(inc) <= 0.005 * inc + 1e-9


@given(money, st.floats(min_value=0, max_value=1e12))
def test_bank_kpn_between_rates(t, sme):
    k = bank_kpn(t, sme)
    assert 0.20 * t - 1e-6 <= k <= 0.25 * t + 1e-6


@given(money, money, money)
def test_foreign_credit_is_min(a, b, c):
    r = foreign_tax_credit(a, b, c)
    assert r <= min(a, b, c) + 1e-9 and r >= 0


@given(money, money)
def test_loss_compensation_conserves(loss, gain):
    used, left = compensate_same_kind(loss, gain)
    assert used + left == pytest.approx(loss, abs=1e-6, rel=1e-9) and 0 <= used <= gain + 1e-6 and left >= -1e-9


@given(st.integers(0, 366), st.integers(0, 366))
def test_residency_monotone_in_days(a, b):
    lo, hi = sorted((a, b))
    assert (not permanent_stay(lo)) or permanent_stay(hi)
    assert (not individual_resident(lo)) or individual_resident(hi)


@given(st.lists(st.tuples(st.dates(min_value=date(2024, 1, 1), max_value=date(2027, 12, 31)), st.integers(0, 400)), max_size=5), dates)
def test_days_in_window_bounded(stays, end):
    intervals = [(a, a + timedelta(days=n)) for a, n in stays]
    d = days_in_kz_12_months(intervals, end)
    assert 0 <= d <= sum(n + 1 for _, n in stays)
    assert d <= 366 * max(1, len(intervals))


@given(st.floats(min_value=0, max_value=1e12), st.floats(min_value=0, max_value=1e12))
def test_gain_nonneg_and_monotone(price, cost):
    assert gain_on_sale(price, cost) >= 0
    assert derivative_gain(price, cost) == gain_on_sale(price, cost)
    assert gain_on_sale(price + 1, cost) >= gain_on_sale(price, cost)


@given(st.lists(st.tuples(st.floats(min_value=1, max_value=1e4), st.floats(min_value=0, max_value=1e9)), min_size=1, max_size=6),
       st.floats(min_value=0, max_value=1))
def test_fifo_cost_bounded(lots, frac):
    total_qty = sum(q for q, _ in lots)
    total_cost = sum(c for _, c in lots)
    c = fifo_cost(lots, total_qty * frac)
    assert -1e-6 <= c <= total_cost + 1e-3


@given(st.floats(min_value=85000, max_value=5e7), st.floats(min_value=0, max_value=1e6))
def test_employer_cost_monotone(g, d):
    from nk.social.contrib import employer_cost
    c1, c2 = employer_cost(g), employer_cost(g + d)
    assert c2.total >= c1.total - 1e-6


@given(st.floats(min_value=0, max_value=1e10), st.sampled_from([1, 2, 3, 4, 5, 6]), st.dates(min_value=date(2020, 1, 1), max_value=date(2026, 12, 31)),
       st.integers(0, 2000))
def test_real_estate_gain_nonincreasing_in_holding(price, _k, reg, extra):
    from nk.ipn.property import real_estate_gain
    sale = reg + timedelta(days=400)
    longer = sale + timedelta(days=extra)
    assert real_estate_gain(price, 1e6, reg, longer) <= real_estate_gain(price, 1e6, reg, sale) + 1e-6      # дольше владение: доход не больше


@given(st.floats(min_value=0, max_value=1e9), st.floats(min_value=0, max_value=1e9))
def test_claim_assignment_variants_ordered(price, nominal):
    from nk.ipn.ip_income import claim_assignment_gain
    acquired = nominal / 2
    assert claim_assignment_gain(price, nominal, acquired) <= claim_assignment_gain(price, nominal, acquired, variant='B') + 1e-6      # Р-10: вариант Б не меньше А
