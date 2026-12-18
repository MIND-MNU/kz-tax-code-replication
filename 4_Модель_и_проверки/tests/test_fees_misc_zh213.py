from nk.fees import plata_misc as M
from nk.land import tax as L
from nk.property import legal as PL, individual as PI
from nk.transport import tax as T


def test_road_ad_fee_no_notice():
    assert M.ad_monthly_fee_road('approach', 3) == 34_600 and M.ad_monthly_fee_road('approach', 3, no_notice=True) == 69_200


def test_trust_state_payer_art67():
    for f, a in ((L.payer_in_special_case, 'trust_state'), (PL.payer_in_case, 'trust_state'), (PI.payer_in_case, 'trust_state')):
        assert f(a) == 'manager' and f(a, contract_other_payer=True) == 'by_general_rules' and f(a, electric_grid_exception=True) == 'by_general_rules'
    assert T.payer('owner', True, trust_state=True) == 'manager' and T.payer('owner', True, trust_state=True, electric_grid_exception=True) == 'owner'
