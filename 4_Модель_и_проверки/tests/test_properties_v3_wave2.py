"""Пункт 11.33 (В3-12): свойства модулей второй волны: земля (НК ст. 570-587), имущество физлиц (ст. 602), транспорт (ст. 565).
Неотрицательность, монотонность, непрерывность шкалы, потолки, линейность по доле и месяцам, независимость от порядка."""
from hypothesis import given, settings, strategies as st
from nk.property import individual as PI
from nk.land.tax import Parcel, annual_tax as land_tax
from nk.transport.tax import Vehicle, annual_tax as car_tax

val = st.floats(min_value=0, max_value=2e9, allow_nan=False)


@given(val)
def test_progressive_nonneg_and_below_value(v):
    t = PI.progressive_tax(v)
    assert 0 <= t <= v  # НК ст. 602 п. 1: налог не больше стоимости объекта


@given(val, st.floats(min_value=0, max_value=1e8, allow_nan=False))
def test_progressive_monotone_and_marginal_cap(v, d):
    a, b = PI.progressive_tax(v), PI.progressive_tax(v + d)
    assert b >= a - 0.011
    assert b - a <= 0.02 * d + 0.011  # предельная ставка шкалы не выше 2% (свыше 450 млн)


def test_progressive_continuous_at_every_bracket_edge():
    for hi, fixed, pct, lo in PI.PROGRESSIVE[:-1]:
        assert abs(PI.progressive_tax(hi) - PI.progressive_tax(hi + 0.01)) <= 0.011


@given(st.floats(min_value=1e4, max_value=1e9, allow_nan=False))
def test_progressive_effective_rate_nondecreasing_in_steps(v):
    # вертикальная справедливость: эффективная ставка не падает с ростом стоимости
    assert PI.progressive_tax(v * 2) / (v * 2) >= PI.progressive_tax(v) / v - 1e-6


area = st.floats(min_value=0, max_value=1e6, allow_nan=False)
ROWS = st.sampled_from([1, 2, 3, 5, 10, 22, 25])


@given(ROWS, area, area, st.booleans())
def test_land_settlement_nonneg_monotone_in_area(row, a, b, housing):
    lo, hi = sorted((a, b))
    t1 = land_tax(Parcel('settlement', lo, row=row, housing=housing))
    t2 = land_tax(Parcel('settlement', hi, row=row, housing=housing))
    assert 0 <= t1 <= t2 + 0.011


@given(st.floats(min_value=1, max_value=100), st.floats(min_value=0, max_value=1e5), st.sampled_from(['steppe', 'desert']))
def test_land_agri_nonneg_and_scales_with_area(ball, ha, zone):
    t = land_tax(Parcel('agri', ha, bonitet=ball, zone=zone))
    assert t >= 0
    assert abs(land_tax(Parcel('agri', 2 * ha, bonitet=ball, zone=zone)) - 2 * t) <= 0.02


@given(st.floats(min_value=1, max_value=1e5, allow_nan=False), st.integers(1, 12), st.integers(0, 12))
def test_land_months_monotone_and_share_linear(a, m1, m2):
    p = Parcel('settlement', a, row=3)
    lo, hi = sorted((m1, m2))
    assert land_tax(p, months=lo) <= land_tax(p, months=hi) + 0.011
    assert land_tax(p, share=0.5) <= land_tax(p) + 0.011


@given(st.floats(min_value=-0.5, max_value=0.5), st.floats(min_value=-0.5, max_value=0.5))
def test_land_local_adjustment_monotone(x, y):
    lo, hi = sorted((x, y))
    p = Parcel('settlement', 1000, row=3)
    assert land_tax(p, adj=lo) <= land_tax(p, adj=hi) + 0.011


@given(st.integers(0, 9000), st.integers(0, 9000), st.sampled_from([2026, 2010, 1990]), st.booleans())
def test_car_tax_nonneg_monotone_in_engine(c1, c2, year, flag):
    lo, hi = sorted((c1, c2))
    t1 = car_tax(Vehicle('car', engine_cc=lo, year_made=year), coef_on_surcharge=flag)
    t2 = car_tax(Vehicle('car', engine_cc=hi, year_made=year), coef_on_surcharge=flag)
    assert 0 <= t1 <= t2 + 0.011


@given(st.integers(0, 9000), st.sampled_from([2026, 2010, 1990]))
def test_car_tax_variants_ordered(cc, year):
    # развилка Р2-2: коэффициент на всю сумму (A) не больше, чем только на ставку (B): надбавка не уменьшается
    v = Vehicle('car', engine_cc=cc, year_made=year)
    assert car_tax(v, coef_on_surcharge=True) <= car_tax(v, coef_on_surcharge=False) + 0.011


# --- нерезиденты (НК ст. 682), ЭК (ст. 827), ЕАЭС (ст. 518), недропользование (ст. 757 п. 12) ---
from nk.nonres import rates as NR
from nk.ecom.foreign_vat import vat_amount, vat_excluded
from nk.eaeu.vat import import_base
from nk.subsoil.accounting import allocate

inc = st.floats(min_value=0, max_value=1e13, allow_nan=False)
cat = st.sampled_from(NR.CATEGORIES)


@given(cat, inc, st.booleans())
def test_nonres_nonneg_ceiling_20pct(c, x, haven):
    t = NR.tax_at_source(c, x, haven=haven)
    assert 0 <= t <= 0.20 * x + 1e-6  # высшая ставка ст. 682: 20%


@given(cat, inc, inc, st.booleans())
def test_nonres_monotone_in_income(c, a, b, haven):
    lo, hi = sorted((a, b))
    assert NR.tax_at_source(c, lo, haven=haven) <= NR.tax_at_source(c, hi, haven=haven) + 1e-6


@given(inc, cat)
def test_nonres_haven_not_below_ordinary_without_treaty(x, c):
    assert NR.tax_at_source(c, x, haven=True) + 1e-6 >= NR.tax_at_source(c, x, haven=False) - 1e-6 or c == 'gambling'


def test_nonres_tiered_continuous_at_cap():
    for c, lim in (('dividend_25', 230_000), ('art693_p3', 8_500)):
        cap = lim * NR.MRP_2026
        assert abs(NR.tax_at_source(c, cap + 1) - NR.tax_at_source(c, cap) - 0.15) < 1e-6  # обрыва нет: +1 тг даёт +15 тиын


@given(inc, st.booleans())
def test_nonres_variants_hub_ordered(x, haven):
    # Р2-3-1: приоритет п. 2 (20%) не ниже, чем без приоритета (5% хаба)
    kw = dict(haven=haven, astana_hub_art17=True)
    assert NR.tax_at_source('dividend_25', x, haven_priority=True, **kw) + 1e-6 >= NR.tax_at_source('dividend_25', x, haven_priority=False, **kw) - 1e-6


@given(inc, inc)
def test_ecom_vat_nonneg_monotone_16pct(a, b):
    lo, hi = sorted((a, b))
    assert 0 <= vat_amount(lo) <= vat_amount(hi) + 1e-6
    assert abs(vat_amount(a) - 0.16 * a) < 1e-3


@given(inc, inc)
def test_ecom_excluded_base_between_zero_and_sale(s, o):
    assert 0 <= vat_excluded(s, o) <= s + 1e-6


@given(st.floats(0, 1e12), st.floats(0, 1e12), st.floats(0, 1e12), st.booleans())
def test_eaeu_import_base_nonneg_monotone_in_price(p, e, x, sep):
    r = import_base(p, e, x, None, sep)
    r2 = import_base(p + 1000, e, x, None, sep)
    assert r['extra_tax_on_min_price_gap'] == 0.0
    assert r2['base'] >= r['base'] - 1e-3
    if not sep:
        assert r['base'] >= p


@given(st.floats(0, 1e12), st.floats(0, 1e12), st.floats(1, 1e12))
def test_eaeu_min_price_gap_decreases_with_declared_price(p1, p2, mn):
    lo, hi = sorted((p1, p2))
    assert import_base(lo, 0, 0, mn)['extra_tax_on_min_price_gap'] >= import_base(hi, 0, 0, mn)['extra_tax_on_min_price_gap'] - 0.011


@given(st.floats(0, 1e12), st.lists(st.floats(0, 1e9), min_size=1, max_size=8))
def test_subsoil_allocate_nonneg_and_rounding_residual_bounded(amount, parts):
    r = allocate(amount, {i: v for i, v in enumerate(parts)})
    assert all(v >= 0 for v in r.values())
    if sum(parts) > 0:  # Н2-4-10: остаток округления долей до 0,01% не больше n * 0,005% от суммы
        assert abs(sum(r.values()) - amount) <= amount * len(parts) * 0.00005 + 1e-6


# --- согласованность вариантов развилок (В3-12 п. 4): упорядоченность A и B на всей области ---
from nk.kpn import gains as KG
from nk.kpn.reduction_337 import sunset_active, exempt_income_reduction
from nk.land.tax import base_rate


@given(st.floats(-1e12, 1e12), st.floats(0, 1e12))
def test_fork_r16_variant_a_not_below_b(value, cost):
    # Р-16 (ст. 252 п. 2 пп. 3)): вариант А (убыток 0) не меньше варианта Б (результат со знаком); без реорганизации варианты равны
    a = KG.disposal_result('debt', value, cost, debt_reorganization=True, reading='A')
    b = KG.disposal_result('debt', value, cost, debt_reorganization=True, reading='B')
    assert a >= b
    assert KG.disposal_result('debt', value, cost, reading='A') == KG.disposal_result('debt', value, cost, reading='B')


@given(st.integers(2025, 2035))
def test_fork_r18_sub13_a_implies_b(year):
    # Р-18 (ст. 848 п. 2): вариант А (до 01.01.2027) действует в подмножестве лет варианта Б (до 01.01.2029)
    assert (not sunset_active('sub13', year, 'A')) or sunset_active('sub13', year, 'B')
    assert exempt_income_reduction(13, 100.0, year, 'A') <= exempt_income_reduction(13, 100.0, year, 'B')


@given(st.sampled_from([1, 2, 3, 5, 10]), st.sampled_from(['azs', 'casino']), st.booleans())
def test_fork_r2_a2_2_variant_a_not_below_b(row, use, unused):
    p = Parcel('settlement', 1000, row=row, use=use, unused_construction=unused)
    assert base_rate(p, 'A') >= base_rate(p, 'B') - 1e-9
    q = Parcel('settlement', 1000, row=row)
    assert base_rate(q, 'A') == base_rate(q, 'B')


def test_switch_inventory_complete():
    from nk.analysis.razvilki_switch import switches
    s = switches()
    assert len(s) >= 73
    assert ('nk/land/tax.py', 'base_rate', 'reading') in s


# --- независимость от порядка месяцев (В3-12 п. 3) ---
from nk.ipn import worker as W
import random


@given(st.lists(st.floats(0, 2e7), min_size=12, max_size=12), st.integers(0, 10**6))
def test_order_annual_cumulative_tax_invariant(m, seed):
    # налог по итогам года (нарастающий итог декабря) не зависит от порядка месяцев: взносы считаются по месяцу, вычеты по сумме
    m2 = m[:]
    random.Random(seed).shuffle(m2)
    a, b = W.withhold_year(m)[-1].ipn_cum, W.withhold_year(m2)[-1].ipn_cum
    assert abs(a - b) < 1e-4


def test_order_withheld_not_invariant_n37_1():
    # нарушение закреплено: сумма удержаний зависит от порядка месяцев (Н3.7-1, НК ст. 441)
    early, late = [1_000_000.0] * 6 + [0.0] * 6, [0.0] * 6 + [1_000_000.0] * 6
    w = lambda m: sum(r.ipn_withheld for r in W.withhold_year(m))
    assert w(early) != w(late)


# --- Запуск 7 (В3-12): КИК (НК ст. 335 п. 2) и имущество юрлиц (НК ст. 591, 593) ---
from nk.kpn2 import cfc_profit as CFC
from nk.property import legal as PL

_pos = st.floats(min_value=0, max_value=1e10, allow_nan=False)
_sh = st.floats(min_value=0, max_value=1, allow_nan=False)


@given(_pos, _pos, _pos, _pos)
def test_cfc_f1_nonneg_monotone_and_capped(p, u, ub, d):
    a = CFC.single_cfc_profit(p, 'reductions_and_losses', u, ub)
    b = CFC.single_cfc_profit(p + d, 'reductions_and_losses', u, ub)
    assert 0 <= a <= p  # прибыль к налогообложению не больше финансовой прибыли
    assert b >= a - 1e-4 and b - a <= d + 1e-4  # скачка нет (допуск: ошибка float на 1e10): прирост не больше прироста базы


@given(_pos, _sh)
def test_cfc_f2_between_zero_and_profit_and_haven_full(p, s):
    v = CFC.single_cfc_profit(p, 'passive_share', passive_share=s)
    assert 0 <= v <= p + 1e-6
    assert CFC.single_cfc_profit(p, 'passive_share', passive_share=s, haven_registered=True) == p


@given(_pos, _pos, _pos)
def test_cfc_haven_ignores_reductions_and_losses(p, u, ub):
    assert CFC.single_cfc_profit(p, 'reductions_and_losses', u, ub, haven_registered=True) == p


@given(st.lists(st.tuples(_pos, _sh), min_size=1, max_size=6), st.randoms())
def test_cfc_total_order_independent(pairs, rnd):
    pr = [x for x, _ in pairs]
    sh = [y for _, y in pairs]
    idx = list(range(len(pairs)))
    rnd.shuffle(idx)
    a = CFC.total_cfc_profit(pr, sh)
    b = CFC.total_cfc_profit([pr[i] for i in idx], [sh[i] for i in idx])
    assert abs(a - b) <= 1e-6 * max(1.0, abs(a))


def test_cfc_mixed_formulas_rejected():
    import pytest
    with pytest.raises(ValueError):
        CFC.total_cfc_profit([1.0, 2.0], [1.0, 1.0], formulas=['passive_share', 'reductions_and_losses'])


@given(st.lists(_pos, min_size=13, max_size=13), st.randoms())
def test_property_average_value_order_independent_and_bounded(vals, rnd):
    a = PL.average_annual_value(vals)
    sh = list(vals)
    rnd.shuffle(sh)
    assert abs(a - PL.average_annual_value(sh)) <= 1e-6 * max(1.0, a)
    assert min(vals) - 1e-6 <= a <= max(vals) + 1e-6


@given(_pos, st.floats(min_value=0, max_value=0.05, allow_nan=False), _sh, _sh)
def test_property_legal_tax_nonneg_linear_in_share(b, r, s1, s2):
    t1, t2 = PL.annual_tax(b, r, share=s1), PL.annual_tax(b, r, share=s2)
    assert t1 >= 0 and t2 >= 0
    if s1 <= s2:
        assert t1 <= t2 + 0.011
    assert PL.annual_tax(b, r, agri_producer_reduction=True) <= PL.annual_tax(b, r) + 0.011


def test_property_current_payer_strict_threshold():
    r = 0.015
    b = PL.CURRENT_PAYMENTS_MRP * PL.MRP_2026 / r
    assert not PL.current_payer(b, r)  # ровно 300 МРП не платят (ст. 596 п. 1)
    assert PL.current_payer(b + 1, r)


# --- НДПИ по цене (НК ст. 781 п. 1 пп. 3), 4)): ставка не убывает, но чистая выручка после налога убывает у порога (Н3.7-24) ---
from nk.subsoil import ndpi_min as NM


@given(st.floats(min_value=1, max_value=6000, allow_nan=False), st.floats(min_value=0, max_value=500, allow_nan=False))
def test_gold_rate_monotone_in_price(p, d):
    assert NM.gold_rate(p + d) >= NM.gold_rate(p)
    assert 0.075 <= NM.gold_rate(p) <= 0.11


def test_gold_net_revenue_drops_at_every_threshold_h3_7_24():
    # нарушение закреплено: на каждом пороге цена +0,01 даёт меньшую выручку после налога (обрыв, Н3.7-24)
    for lim, _ in NM.GOLD[:-1]:
        net = lambda p: p - p * NM.gold_rate(p)
        assert net(lim + 0.01) < net(lim)


def test_gold_dead_zone_at_3800_is_42_70():
    net = lambda p: p * (1 - NM.gold_rate(p))
    assert abs(net(3842.70) - net(3800)) < 0.01
    assert net(3842.0) < net(3800)


# --- В3-15: переключатели не по имени reading/variant ---
def test_switch_inventory_with_suffix_and_other_names():
    from nk.analysis.razvilki_switch import switches
    s = switches()
    assert len(s) >= 121
    for key in [('nk/excise/tax.py', 'is_payer', 'assembly_reading'), ('nk/kpn/deductions.py', 'purchase_deduction', 'cash_variant'),
                ('nk/total.py', 'ip_general', 'so_deductible'), ('nk/transport/tax.py', 'annual_tax', 'coef_on_surcharge'),
                ('nk/transition.py', 'housing_exempt', 'boundary'), ('nk/prefs/hub.py', 'hub_kpn', 'literal'),
                ('nk/property/legal.py', 'rate', 'p7_reading'), ('nk/transport/tax.py', 'org_tax', 'truck_reading')]:
        assert key in s, key


def test_boundary_switch_differs_only_on_start_date():
    """Р2-4-20: варианты boundary 'A' и 'B' расходятся только для даты 01.01.2026 (граница ст. 841)."""
    from datetime import date, timedelta
    from nk.transition import housing_exempt
    sale = date(2027, 6, 1)
    reg0 = date(2026, 1, 1)   # held 1.4 года: по А (после) нужно 2 года, по Б (до) нужен 1 год
    assert housing_exempt(reg0, sale, 'A') is False and housing_exempt(reg0, sale, 'B') is True
    for d in (date(2025, 12, 31), date(2026, 1, 2), date(2025, 1, 1), date(2026, 3, 1)):
        assert housing_exempt(d, sale, 'A') == housing_exempt(d, sale, 'B'), d
