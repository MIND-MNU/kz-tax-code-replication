import pytest
from nk.kpn import reduction_337 as R

MRP = 4325


def test_charity_and_others():
    assert R.charity(5e6, 100e6) == 4e6 and R.charity(5e6, 100e6, monitored=True) == 3e6 and R.charity(1e6, 100e6) == 1e6
    assert R.disabled_workers_reduction(1000, 100) == 2050
    assert R.training_reduction(500 * MRP) == 120 * MRP and R.training_reduction(10, first_time=False) == 0
    assert R.rnd_reduction(100) == 200
    assert R.lease_reduction(100, 1000) == 50 and R.lease_reduction(1000, 100) == 50
    assert R.total_reduction([1, 2, 3]) == 6


def test_securities_gain_reduction():
    assert R.securities_gain_reduction(100, 'listed') == 100 and R.securities_gain_reduction(100, 'listed', listed_open_trading=False) == 0
    assert R.securities_gain_reduction(100, 'agency') == 100
    assert R.securities_gain_reduction(100, 'shares', hold_years=3.1) == 100
    assert R.securities_gain_reduction(100, 'shares', hold_years=3.0) == 0
    assert R.securities_gain_reduction(100, 'debt', hold_years=5, issuer_subsoil=True) == 0
    assert R.securities_gain_reduction(100, 'debt', hold_years=5, subsoil_share=0.5) == 100
    with pytest.raises(ValueError):
        R.securities_gain_reduction(1, 'x')


def test_nonprofit_and_disabled():
    t, sh = R.nonprofit_income_split(1000, 800)
    assert t == 200 and sh == pytest.approx(0.2) and R.nonprofit_deductible_expenses(500, sh) == pytest.approx(100)
    assert R.nonprofit_income_split(0, 0) == (0, 0)
    assert R.disabled_org_status(51, 100, 51, 100, new_org=True) and not R.disabled_org_status(50, 100, 60, 100, new_org=True) and not R.disabled_org_status(60, 100, 50, 100, new_org=True)
    assert R.disabled_org_kpn_reduction(1000, 10, 0.95) == 1000
    assert R.disabled_org_kpn_reduction(1000, 5, 0.95) == 500
    assert R.disabled_org_kpn_reduction(1000, 2, 0.95) == 0
    assert R.disabled_org_kpn_reduction(1000, 12, 0.89) == 0 and R.disabled_org_kpn_reduction(1000, 12, 0.95, double_employment=True) == 0


def test_training_nonemployee_and_endowment():
    assert R.training_nonemployee_reduction(100, True, 3) == 100 and R.training_nonemployee_reduction(100, True, 2.9) == 0
    assert R.training_nonemployee_reduction(100, False, 5) == 0
    assert R.endowment_reduction(100, True, True, True) == 100 and R.endowment_reduction(100, True, False, True) == 0


def test_exempt_income():
    assert R.exempt_income_reduction(14, 500) == 500 and len(R.EXEMPT_INCOME_337) == 7
    with pytest.raises(KeyError):
        R.exempt_income_reduction(8, 1)


def test_npo_social_sphere_330():
    """Пример аудитора: НКО социальной сферы, налогооблагаемый доход 10 000 000: исчислено по ставке 20% (2 000 000), к уплате 0 (ст. 330)."""
    from nk.kpn.reduction_337 import npo_social_kpn
    assert npo_social_kpn(10_000_000, True, True) == (2_000_000, 0.0)
    assert npo_social_kpn(10_000_000, False, True) == (500_000, 500_000)       # не НКО (ТОО в социальной сфере): ставка 5%
    # НК ст. 357 п. 2 пп. 3) (sources/nk/st_0357.txt, строка 11): «от деятельности организаций, осуществляющих деятельность в социальной сфере, кроме
    # применяющих статью 330 настоящего Кодекса, – 5 процентов за налоговый период с 1 января 2026 года по 31 декабря 2026 года»; ст. 15 п. 1
    # (sources/nk/st_0015.txt, строка 2): такой организацией «признается юридическое лицо, осуществляющее один или несколько видов деятельности в
    # социальной сфере, указанных в пункте 2 настоящей статьи, доходы от которых с учетом доходов, предусмотренных пунктом 3 настоящей статьи,
    # составляют не менее 90 процентов совокупного годового дохода». Условия не выполнены: лицо не организация социальной сферы, ставка пп. 5)
    # «от иной деятельности, не предусмотренной подпунктами 1), 2), 3) и 4) настоящего пункта, – 20 процентов». Раньше здесь было закреплено 500 000.
    assert npo_social_kpn(10_000_000, True, False) == (2_000_000, 2_000_000)   # НКО без выполнения условий ст. 15: 20%
    assert npo_social_kpn(10_000_000, False, False) == (2_000_000, 2_000_000)  # не НКО и не организация социальной сферы: 20%
    assert npo_social_kpn(10_000_000, True, False, sez_participant=True) == (2_000_000, 2_000_000)
    with pytest.raises(ValueError):
        npo_social_kpn(10_000_000, True, None)                                 # признак ст. 15 по умолчанию не подставляется
    assert npo_social_kpn(10_000_000, False, True, year=2027) == (1_000_000, 1_000_000)


def test_a74_nonprofit_and_disabled():
    import nk.kpn.reduction_337 as R
    assert R.nonprofit_income_split(100, 60) == (40, 0.4)
    assert R.nonprofit_income_split(100, 60, no_distribution=False) == (100, 1.0)
    assert R.nonprofit_income_split(100, 60, form='institution') == (100, 1.0)
    assert R.disabled_org_status(6, 10, 60, 100, prev=(4, 10, 40, 100)) is False
    assert R.disabled_org_status(6, 10, 60, 100, prev=(6, 10, 60, 100)) is True
    assert R.disabled_org_status(6, 10, 60, 100, new_org=True) is True
    with pytest.raises(ValueError):
        R.disabled_org_status(6, 10, 60, 100)


def test_a75():
    assert R.securities_gain_reduction(1_000_000, 'listed', gov_emission='mof') == 500_000
    assert R.securities_gain_reduction(1_000_000, 'listed', gov_emission='other') == 0
    assert R.securities_gain_reduction(100, 'holding_remuneration') == 100
    assert R.securities_gain_reduction(100, 'holding_remuneration', until_2031=False) == 0
    assert 'холдинг' in R.EXEMPT_INCOME_337[9]
    assert R.training_nonemployee_reduction(100, False, 0, reimbursed_by_person=30) == 30
    assert R.training_nonemployee_reduction(100, True, 3) == 100


def test_a76_sunset_fork_r18():
    assert R.sunset_active('sub13', 2026) and not R.sunset_active('sub13', 2027)
    assert R.sunset_active('sub13', 2027, 'B') and not R.sunset_active('sub13', 2029, 'B')
    assert not R.sunset_active('part3', 2031) and not R.sunset_active('part3', 2031, 'B')


def test_a75b_training_months():
    assert R.training_reduction(500 * 4325, 4325, status_months=6) == 60 * 4325
    assert R.training_reduction(500 * 4325, 4325, in_social_registry=False) == 0


def test_sunset_year_wiring():
    from nk.kpn.source import source_tax
    from nk.kpn.deduct_other import non_deductible
    assert R.securities_gain_reduction(1_000_000, 'listed', gov_emission='mof', year=2030) == 500_000
    assert R.securities_gain_reduction(1_000_000, 'listed', gov_emission='mof', year=2031) == 0
    assert source_tax('remuneration', 1e9, exemption=18, year=2028) == 0
    assert source_tax('remuneration', 1e9, exemption=18, year=2029) == 150_000_000
    assert non_deductible('national_film_income', 100, year=2027) == 100 and non_deductible('national_film_income', 100, year=2028) == 0
    assert non_deductible('subsidized_costs', 100, year=2028) == 100 and non_deductible('subsidized_costs', 100, year=2029) == 0


def test_charity_horizontal_monitoring_excluded():
    assert R.charity(5e6, 100e6, monitored=True, horizontal_monitoring=True) == 4e6
    from nk.kpn.deductions import charity_reduction
    assert charity_reduction(5e6, 100e6, monitored=True, horizontal_monitoring=True) == 4e6


def test_a115_hub_deposit_sunset():
    from nk.kpn.source import source_tax
    assert source_tax('remuneration', 1e7, exemption=16, year=2028, hub_participant=True) == 0
    assert source_tax('remuneration', 1e7, exemption=16, year=2029, hub_participant=True) == 1_500_000
    assert source_tax('remuneration', 1e7, exemption=16, year=2029) == 0


def test_b10_337_exempt_sunset():
    assert R.exempt_income_reduction(15, 500, year=2027) == 500 and R.exempt_income_reduction(15, 500, year=2028) == 0
    assert R.exempt_income_reduction(10, 500, year=2028) == 500 and R.exempt_income_reduction(10, 500, year=2029) == 0
    assert R.exempt_income_reduction(9, 500, year=2030) == 500 and R.exempt_income_reduction(9, 500, year=2031) == 0
    assert R.exempt_income_reduction(14, 500, year=2040) == 500


def test_npo_chapter32_one_article_only():
    from nk.kpn.reduction_337 import npo_chapter32_tax
    kw = dict(total_income=30_000_000, total_expenses=14_000_000, excluded=10_000_000, disabled_count=5, income_share_participation=0.95)
    with pytest.raises(ValueError):
        npo_chapter32_tax(331, **kw)
    assert round(npo_chapter32_tax(329, **kw)) == 2_133_333
    assert npo_chapter32_tax(330, **kw, meets_social_sphere_conditions=True) == 0.0
    with pytest.raises(ValueError):
        npo_chapter32_tax(332, **kw)


def test_npo_331_requires_disabled_org_status():
    """НК ст. 331 п. 1: без статуса (5 из 100 работников) уменьшения нет."""
    from nk.kpn.reduction_337 import npo_chapter32_tax
    kw = dict(total_income=30_000_000, total_expenses=14_000_000, disabled_count=5, income_share_participation=0.95)
    assert npo_chapter32_tax(331, **kw, status_args=(5, 100, 1, 10, None, True)) == 3_200_000
    assert npo_chapter32_tax(331, **kw, status_args=(60, 100, 6, 10, (60, 100, 6, 10))) == 1_600_000
    assert npo_chapter32_tax(331, **kw, disabled_status=False) == 3_200_000
    with pytest.raises(ValueError):
        npo_chapter32_tax(331, **kw)
