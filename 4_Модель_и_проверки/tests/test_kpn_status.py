import pytest
from nk.kpn.status import social_sphere_org, astana_hub_participant, agri_coop_provisions_apply
from nk.kpn.rates import agri_with_subsidies


def test_social_sphere_90_percent():
    assert social_sphere_org(100e6, 85e6, 6e6) and not social_sphere_org(100e6, 85e6) and not social_sphere_org(100e6, 95e6, excise_income=1)


def test_astana_hub_share():
    assert astana_hub_participant(True, 100, 85, 5) and not astana_hub_participant(True, 100, 85) and not astana_hub_participant(False, 100, 100)


def test_agri_coop_land_condition():
    assert not agri_coop_provisions_apply(False) and agri_coop_provisions_apply(False, beekeeping=True)
    assert agri_with_subsidies(10_000_000, 0, 'agri_coop') == pytest.approx(600_000)
    assert agri_with_subsidies(10_000_000, 0, 'agri_coop', coop_has_land=False) == pytest.approx(2_000_000)


def test_g13_land_condition_wired_and_hub_sunset():
    from nk.kpn.rates import kpn_by_activity
    from nk.nds.credit_methods import additional_credit_eligible
    from nk.regimes.core import unified_agent_eligible
    from nk.kpn.reduction_337 import npo_social_kpn
    assert kpn_by_activity(10_000_000, 'agri_coop') == pytest.approx(600_000)
    assert kpn_by_activity(10_000_000, 'agri_coop', coop_has_land=False) == pytest.approx(2_000_000)
    assert not additional_credit_eligible('agri_cooperative', coop_has_land=False)
    assert additional_credit_eligible('agri_cooperative', coop_has_land=False, coop_beekeeping=True)
    assert unified_agent_eligible(True, agri_cooperative=True) and not unified_agent_eligible(True, agri_cooperative=True, coop_has_land=False)
    assert not astana_hub_participant(True, 100, 100, year=2029)
    assert npo_social_kpn(10e6, True, None, incomes=(100e6, 85e6, 6e6, 0))[1] == 0
