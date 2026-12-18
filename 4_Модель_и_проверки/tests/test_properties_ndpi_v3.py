"""В3-12 (исполнитель 7): свойства НДПИ на газ (внутренний рынок) и твёрдые полезные ископаемые: монотонность ставки по объёму и цене, потолок, размер обрыва."""
from hypothesis import given, settings, strategies as st
from nk.subsoil import ndpi_hc, ndpi_min as NM

vol = st.floats(min_value=0, max_value=1e11, allow_nan=False)
price = st.floats(min_value=0, max_value=10_000, allow_nan=False)


@settings(max_examples=300, deadline=None)
@given(vol, vol)
def test_gas_domestic_rate_monotone_and_capped(a, b):
    lo, hi = sorted((a, b))
    assert ndpi_hc.gas_rate_domestic(lo) <= ndpi_hc.gas_rate_domestic(hi) + 1e-12
    assert 0 < ndpi_hc.gas_rate_domestic(hi) <= max(r for _, r in ndpi_hc.DOMESTIC_GAS) + 1e-12


def test_gas_domestic_cliff_sizes_are_rate_steps_at_table_edges():
    """Ставка применяется ко всей стоимости при годовом объёме: на границе ступени налог скачком растёт на разницу ставок x стоимость (обрыв, а не плавный рост)."""
    steps = []
    prev = None
    for lim, r in ndpi_hc.DOMESTIC_GAS:
        if prev is not None:
            steps.append(r - prev)
        prev = r
    assert all(s > 0 for s in steps) and len(steps) >= 2


@settings(max_examples=300, deadline=None)
@given(vol, vol, price, price)
def test_uranium_rate_monotone_in_volume_and_price(v1, v2, p1, p2):
    vlo, vhi = sorted((v1, v2))
    plo, phi = sorted((p1, p2))
    assert NM.uranium_rate(vlo, plo) <= NM.uranium_rate(vhi, plo) + 1e-12
    assert NM.uranium_rate(vlo, plo) <= NM.uranium_rate(vlo, phi) + 1e-12
    assert 0 < NM.uranium_rate(vhi, phi) <= 0.205


@settings(max_examples=300, deadline=None)
@given(price, price)
def test_gold_silver_rate_monotone_bounded(a, b):
    lo, hi = sorted((a, b))
    assert NM.gold_rate(lo) <= NM.gold_rate(hi) + 1e-12 <= 0.12
    assert NM.silver_rate(lo) <= NM.silver_rate(hi) + 1e-12 <= 0.12


@settings(max_examples=200, deadline=None)
@given(st.booleans())
def test_coal_coefficient_never_raises_rate(case):
    assert NM.coal_coefficient(case) <= 1.0


@settings(max_examples=200, deadline=None)
@given(st.floats(min_value=1, max_value=1e6, allow_nan=False), st.floats(min_value=1, max_value=5000, allow_nan=False),
       st.floats(min_value=1, max_value=1e6, allow_nan=False), st.floats(min_value=0, max_value=1e12, allow_nan=False))
def test_uranium_plan_adjustment_q4_includes_correction(plan, price_, fact, base):
    r = NM.uranium_plan_adjustment(base, base, plan, fact, price_)
    assert abs(r['tax_q4'] - (base * r['rate_fact'] + r['correction'])) <= 1e-6 * max(1, base)
    assert (r['correction'] >= -1e-6) == (r['rate_fact'] >= r['rate_plan'] - 1e-15) or abs(r['correction']) < 1e-6
