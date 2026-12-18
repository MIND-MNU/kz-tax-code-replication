import math, pytest
from nk.applied.selhoz.model import FORMS, Farm, burden, _payroll
from nk.applied.selhoz import run
from nk.nds.core import REG_THRESHOLD_MRP
from nk.nds.credit_methods import additional_credit


def f0(**kw):
    d = dict(R=200e6, vat_costs_gross=70e6, other_costs=30e6, n_workers=4, wage_month=250000, area_ha=2000)
    d.update(kw)
    return Farm(**d)


def test_farm_regime_ipn_half_percent_no_vat_no_sn_no_land():
    b = burden('kfh_spec', f0())
    t = b['taxes']
    assert math.isclose(t['ИПН 0,5%'], 0.005 * 200e6)
    assert t['НДС к уплате'] == 0 and t['СН за работников'] == 0 and t['земельный налог'] == 0   # НК ст. 731 п. 1 пп. 1), 4), 6)
    assert math.isclose(t['невозмещаемый входной НДС'], 70e6 * 0.16 / 1.16)


def test_total_is_sum_of_components_all_forms():
    for form in FORMS:
        b = burden(form, f0())
        assert math.isclose(b['total'], sum(b['taxes'].values()))


def test_additional_credit_80_percent_of_difference():
    out, inp = 200e6 * 0.16, 70e6 * 0.16 / 1.16
    b = burden('too_oyr', f0())
    assert math.isclose(b['taxes']['НДС к уплате'], -0.8 * (out - inp))       # НК ст. 490 п. 4; вариант а: НДС сверху у покупателя, нагрузка = минус доп. зачёт
    assert burden('too_oyr', f0(agri_vat_credit=False))['taxes']['НДС к уплате'] == 0
    b2 = burden('too_oyr', f0(price_basis='incl_vat'))                        # вариант б: цена с НДС, НДС к уплате платит хозяйство
    assert math.isclose(b2['taxes']['НДС к уплате'], out - 0.8 * (out - inp))   # Г4-9: исчисленный минус доп. зачёт (к уплате плюс входной НДС поставщикам)


def test_price_basis_unregistered_gets_revenue_times_116():
    a = burden('kfh_spec', f0())['taxes']['ИПН 0,5%']
    b = burden('kfh_spec', f0(price_basis='incl_vat'))['taxes']['ИПН 0,5%']
    assert math.isclose(b, a * 1.16)
    with pytest.raises(ValueError):
        burden('kfh_spec', f0(price_basis='x'))


def test_area_limit_raises_for_farm_regime():
    with pytest.raises(ValueError):
        burden('kfh_spec', f0(area_ha=3501))                              # НК ст. 728 п. 2 пп. 2)
    burden('kfh_spec', f0(area_ha=3500))


def test_coop_own_production_kpn_3_percent_other_activity_6():
    a = burden('too_oyr', f0())['taxes']['КПН']
    assert math.isclose(burden('coop', f0())['taxes']['КПН'], a)              # ст. 357 п. 2 пп. 2) «кроме соответствующих подпункту 1)»
    assert math.isclose(burden('coop', f0(coop_own_production=False))['taxes']['КПН'], 2 * a, rel_tol=1e-9)   # иная деятельность: 6%


def test_reference_values_g4_6_g4_7():
    f = Farm(R=100e6, vat_costs_gross=35e6, other_costs=15e6, n_workers=3, wage_month=250000, area_ha=833.33)
    assert round(burden('coop', f)['total']) == round(burden('too_oyr', f)['total'])


def test_vat_registration_threshold_cliff_goes_down():
    R = REG_THRESHOLD_MRP * 4325.0
    fa = run.farm(R, 'зерно (тонна)')
    fb = run.farm(R + 1, 'зерно (тонна)')
    assert not burden('too_oyr', fa)['vat_registered'] and burden('too_oyr', fb)['vat_registered']
    assert burden('too_oyr', fb)['total'] < burden('too_oyr', fa)['total']
    assert burden('too_oyr', run.farm(R, 'зерно (тонна)', voluntary=True))['vat_registered']


def test_rows_written():
    assert len(run.cliffs()) == 5 and run.grid() and run.sensitivity()


def test_g4_9_incl_vat_burden_matches_cash_balance():
    f = Farm(R=100e6, vat_costs_gross=35e6, other_costs=15e6, n_workers=3, wage_month=250000, area_ha=833.33, price_basis='incl_vat')
    spec, oyr = burden('kfh_spec', f), burden('kfh_oyr', f)
    # нагрузка плательщика: исчисленный минус доп. зачёт (входной НДС уже уплачен поставщикам и возмещён зачётом)
    assert round(spec['total']) == 13330886 and round(oyr['total']) == 15633955
    assert round(oyr['total'] - spec['total']) == 2303069                 # режим легче общего КФХ (вариант б)
    assert round(burden('too_oyr', f)['total'] - spec['total']) == -185746  # тяжелее ТОО


def test_g4_9_vat_threshold_uses_full_turnover_incl_vat():
    R = REG_THRESHOLD_MRP * 4325.0
    assert burden('too_oyr', run.farm(R, 'зерно (тонна)', basis='incl_vat'))['vat_registered']          # R x 1,16 > порога
    assert not burden('too_oyr', run.farm(R / 1.16, 'зерно (тонна)', basis='incl_vat'))['vat_registered']
    assert burden('too_oyr', run.farm(R / 1.16 + 1, 'зерно (тонна)', basis='incl_vat'))['vat_registered']
    assert not burden('too_oyr', run.farm(R, 'зерно (тонна)'))['vat_registered']                        # вариант а: оборот R


def test_g4_8_simplified_not_vat_registered():
    f = f0(R=100e6, vat_costs_gross=35e6, other_costs=15e6, area_ha=833)
    assert burden('too_simpl', f)['vat_registered'] is False
    assert burden('too_oyr', f)['vat_registered'] is True
    assert all(r['НДС_учёт'] is False for r in run.grid() if r['форма'] == 'too_simpl')


def test_g4_11_incl_vat_cash_balance_difference_equals_burden_difference():
    # Г4-11 п. 2: остаток денег хозяйства = выручка с НДС (R x 1,16) минус закупки без входного НДС (он либо зачтён,
    # либо входит в нагрузку как невозмещаемый), прочие затраты, валовая зарплата, платежи в бюджет за вычетом
    # налогов, удержанных из зарплаты. Разница остатков двух форм равна разнице нагрузок с обратным знаком.
    f = Farm(R=100e6, vat_costs_gross=35e6, other_costs=15e6, n_workers=3, wage_month=250000, area_ha=833.33, price_basis='incl_vat')
    bal = {}
    for form in ('kfh_spec', 'kfh_oyr', 'too_oyr', 'too_simpl'):
        b, p = burden(form, f), _payroll(f, form)
        # Г4-12: остаток считается независимо от b['total']: входной НДС закупок уплачен целиком (vat_costs_gross), НДС к уплате считается здесь
        out = f.R * 0.16
        inp = f.vat_costs_gross * 0.16 / 1.16
        vat_pay = (out - inp - additional_credit(out, inp)) if b['vat_registered'] else 0.0      # НК ст. 490 п. 4
        skip = ('НДС к уплате', 'невозмещаемый входной НДС', 'налоги на зарплату (работник и работодатель)')
        other_taxes = sum(v for k, v in b['taxes'].items() if k not in skip)
        bal[form] = f.R * 1.16 - f.vat_costs_gross - f.other_costs - p['gross'] - p['employer'] - other_taxes - vat_pay
    sums = {k: bal[k] + burden(k, f)['total'] for k in bal}
    assert max(sums.values()) - min(sums.values()) < 1e-3, sums
    assert math.isclose(sums['kfh_oyr'], 63232486, abs_tol=1.0), sums      # R = 100 млн, цифра аудита Г4-12
    for a, c in (('kfh_oyr', 'kfh_spec'), ('too_oyr', 'kfh_spec'), ('too_simpl', 'kfh_spec')):
        assert math.isclose(bal[a] - bal[c], -(burden(a, f)['total'] - burden(c, f)['total']), abs_tol=1e-3)
