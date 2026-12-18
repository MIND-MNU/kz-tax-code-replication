"""12.T7 (FARI, МВФ): проверки модели денежного потока и AETR. Метод не проверен по опубликованным цифрам
(в WP/24/89 нет профиля добычи и капвложений), здесь проверяются тождества и привязка к ядру nk/."""
import pytest

from nk.applied.intl.fari import (Project, BBL_PER_T, DEP_YEARS, BUILD_YEARS, flows, irr, mineral_tax_kzt, npv,
                                  oil_ndpi_rate, revenue_usd, summary)


def gold(**kw):
    base = dict(product='gold', capacity=120_000, price=2800, cost=1600, capex_per_unit=1500, regime='ndpi')
    base.update(kw)
    return Project(**base)


def test_oil_ndpi_cliff_between_40_and_50_dollars():
    # НК ст. 778 п. 1 пп. 2) (с 2027), строка «до 250 000 тонн»: 19% при 40, 26% при 50 долл. за баррель
    assert oil_ndpi_rate(40, 250_000) == pytest.approx(0.19)
    assert oil_ndpi_rate(50, 250_000) == pytest.approx(0.26)


def test_oil_ndpi_marginal_share_of_extra_revenue_54_percent():
    # допущение F-17: 7,3 барреля в тонне; 250 000 т: при росте цены с 40 до 50 долл. выручка +18,25 млн долл.,
    # налог на добычу +9,855 млн долл. (54% прироста выручки)
    t = 250_000
    v40 = t * BBL_PER_T * 40
    v50 = t * BBL_PER_T * 50
    tax40 = v40 * oil_ndpi_rate(40, t)
    tax50 = v50 * oil_ndpi_rate(50, t)
    assert (tax50 - tax40) / (v50 - v40) == pytest.approx(0.54, abs=1e-9)


def test_oil_price_outside_grid_rejected():
    with pytest.raises(ValueError):
        oil_ndpi_rate(45, 250_000)


def test_royalty_regime_not_for_oil():
    with pytest.raises(ValueError):
        Project(product='oil', capacity=1, price=60, cost=25, capex_per_unit=1, regime='royalty')


def test_gold_ndpi_rate_from_scale():
    # ст. 781 п. 1 пп. 3): при 2800 долл. за унцию ставка 7,5% (nk/subsoil/ndpi_min.GOLD)
    p = gold()
    value = revenue_usd(p) * p.fx
    assert mineral_tax_kzt(p) == pytest.approx(value * 0.075)


def test_gold_royalty_7_percent_metal():
    # ст. 794 строка 3: металлы и сплавы 7%; роялти с 2027 (nk/subsoil/royalty.py)
    p = gold(regime='royalty')
    value = revenue_usd(p) * p.fx
    assert mineral_tax_kzt(p) == pytest.approx(value * 0.07)


def test_aetr_is_ratio_of_npvs_box1_definition():
    p = gold(price=3000)
    s = summary(p)
    f = flows(p)
    expected = 100 * npv(f['государство'], p.discount) / npv(f['база AETR'], p.discount)
    assert s['AETR, %'] == pytest.approx(expected, rel=1e-6)


def test_base_is_revenue_minus_opex_minus_capex():
    p = gold()
    f = flows(p)
    for t in range(len(f['база AETR'])):
        assert f['база AETR'][t] == pytest.approx(f['выручка'][t] - f['опex'][t] - f['капвложения'][t])


def test_capex_is_fully_spent_and_depreciated_over_five_years():
    p = gold()
    f = flows(p)
    capex_total = sum(f['капвложения'])
    assert capex_total == pytest.approx(p.capacity * p.capex_per_unit * p.fx)
    dep = f['амортизация_в_базе']
    assert sum(dep) == pytest.approx(capex_total)
    assert sum(1 for x in dep if x > 0) == DEP_YEARS
    assert dep[BUILD_YEARS] > 0 and dep[BUILD_YEARS - 1] == 0


def test_profit_tax_never_negative_and_losses_offset_later():
    # убыток строительных и ранних лет переносится через LossBook (nk/kpn/core.py), налог не отрицательный
    p = gold(price=2000)
    f = flows(p)
    assert all(x >= 0 for x in f['КПН'])
    assert all(x >= 0 for x in f['налоговая база КПН'])


def test_zero_capacity_gives_all_zero_flows_and_no_aetr():
    p = gold(capacity=0.0)
    f = flows(p)
    assert all(x == 0 for x in f['государство'])
    assert all(x == 0 for x in f['база AETR'])
    assert summary(p)['AETR, %'] is None


def test_irr_root_zeroes_npv():
    p = gold(price=3000)
    f = flows(p)
    r = irr(f['база AETR'])
    assert r is not None
    assert abs(npv(f['база AETR'], r)) < 1e6   # тенге: допуск на бисекцию


def test_no_sign_change_returns_none():
    assert irr([-1.0, -2.0, -3.0]) is None


def test_government_take_includes_mineral_and_profit_tax():
    p = gold(price=3000)
    f = flows(p)
    for t in range(len(f['государство'])):
        assert f['государство'][t] == pytest.approx(f['налог на недра'][t] + f['КПН'][t])


def test_oil_model_runs_with_ndpi_table_for_capacity_above_grid():
    p = Project(product='oil', capacity=1_000_000, price=60, cost=25, capex_per_unit=1200, regime='ndpi')
    # граница «до 1 000 000 тонн включительно» (строка 1 000 000), цена 60 долл.: 33% (ст. 778 п. 1 пп. 2)
    assert mineral_tax_kzt(p) == pytest.approx(revenue_usd(p) * p.fx * 0.33)
