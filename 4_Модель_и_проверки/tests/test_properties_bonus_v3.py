"""В3-12 (исполнитель 7): свойства подписного бонуса (НК ст. 761, 762): нижняя граница 10 000 МРП, монотонность по запасам и блокам, развилка Р2-4-8, независимость от порядка расширений, старательство по площади."""
from hypothesis import given, settings, strategies as st
from nk.subsoil import bonus as B

money = st.floats(min_value=0, max_value=1e13, allow_nan=False)
blocks = st.integers(min_value=0, max_value=2000)


@settings(max_examples=300, deadline=None)
@given(money, money, money, money, blocks)
def test_start_hc_approved_monotone_in_reserves_floor_10000_mrp(c1, c2, cp, d, n):
    lo, hi = c1, c1 + d
    a, b = B.start_hc_production(True, c=lo, cp=cp, blocks_total=n), B.start_hc_production(True, c=hi, cp=cp, blocks_total=n)
    assert a <= b + 1e-6 * max(b, 1)
    assert a >= B.ARTISAN_MIN_HC * B.MRP - 1e-6      # ст. 761 п. 1 пп. 2): не менее 10 000 МРП (блоки только добавляют)


@settings(max_examples=300, deadline=None)
@given(blocks, blocks)
def test_start_hc_blocks_monotone_and_free_up_to_300(n1, n2):
    lo, hi = sorted((n1, n2))
    assert B.start_hc_production(False, blocks_total=lo) <= B.start_hc_production(False, blocks_total=hi)
    assert B.start_hc_production(False, blocks_total=min(lo, 300)) == B.FIXED['prod_hc_no_reserves'] * B.MRP


@settings(max_examples=300, deadline=None)
@given(money, money, st.integers(min_value=2, max_value=2000), st.integers(min_value=1, max_value=1999))
def test_start_hc_mixed_blocks_variant_B_not_above_A_r2_4_8(c, cp, n, k):
    k = min(k, n - 1)
    a = B.start_hc_production(True, c=c, cp=cp, blocks_total=n, blocks_approved=k, unapproved_pro_rata=False)
    b = B.start_hc_production(True, c=c, cp=cp, blocks_total=n, blocks_approved=k, unapproved_pro_rata=True)
    assert b <= a + 1e-6 * max(a, 1)
    assert b >= B.ARTISAN_MIN_HC * B.MRP - 1e-6


@settings(max_examples=300, deadline=None)
@given(st.floats(min_value=1e6, max_value=1e12, allow_nan=False), st.floats(min_value=1, max_value=1e6, allow_nan=False),
       st.floats(min_value=0, max_value=5e5, allow_nan=False), st.floats(min_value=0, max_value=5e5, allow_nan=False))
def test_expansion_cumulative_is_order_independent_and_additive(bonus, area, a, b):
    """ст. 761 п. 5 часть последняя: два расширения подряд равны одному на сумму площадей (накопленный итог)."""
    two = B.expansion_bonus_cumulative(bonus, area, 0.0, a) + B.expansion_bonus_cumulative(bonus, area, a, b)
    one = B.expansion_bonus_cumulative(bonus, area, 0.0, a + b)
    assert abs(two - one) <= 1e-9 * max(abs(one), 1)
    assert B.expansion_bonus_cumulative(bonus, area, a, b) >= -1e-9


@settings(max_examples=300, deadline=None)
@given(st.floats(min_value=0, max_value=50_000, allow_nan=False), st.floats(min_value=0, max_value=50_000, allow_nan=False))
def test_artisan_license_bonus_monotone_and_variants(a, b):
    lo, hi = sorted((a, b))
    for ue in (True, False):
        assert B.license_bonus('artisan', area_m2=lo, upper_exclusive=ue) <= B.license_bonus('artisan', area_m2=hi, upper_exclusive=ue)
    assert B.license_bonus('artisan', area_m2=lo, upper_exclusive=False) <= B.license_bonus('artisan', area_m2=lo, upper_exclusive=True)


def test_artisan_edges_17000_33000_50000():
    m = B.MRP
    assert B.license_bonus('artisan', area_m2=17_000, upper_exclusive=True) == 12 * m
    assert B.license_bonus('artisan', area_m2=17_000, upper_exclusive=False) == 9 * m
    assert B.license_bonus('artisan', area_m2=33_000, upper_exclusive=True) == 15 * m
    assert B.license_bonus('artisan', area_m2=33_000, upper_exclusive=False) == 12 * m
    assert B.license_bonus('artisan', area_m2=50_000, upper_exclusive=True) == 15 * m
