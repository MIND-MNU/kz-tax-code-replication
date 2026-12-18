from datetime import date
import pytest
from nk.social.sn import (is_payer, object_employer, payment_deadline, return_deadline, sn_employer, sn_ip,
                          sn_state_institution)
from nk.social.contrib import social_tax

MRP = 4325


@pytest.mark.parametrize('k,exp', [('ip', True), ('legal_resident', True), ('nonresident_branch', True),
                                   ('simplified_regime', False), ('self_employed_regime', False),
                                   ('farm_regime', False), ('disabled_specialized_org', False)])
def test_is_payer(k, exp):
    assert is_payer(k) is exp


def test_object_min_14_mrp():
    assert object_employer(20000, 2000, 400) == 14 * MRP
    assert object_employer(20000, 2000, 400, hire_or_dismiss_month=True) == 17600
    assert object_employer(300000, 30000, 6000) == 264000


def test_sn_rates():
    assert sn_employer(1000) == 60
    assert sn_employer(1000, agri=True) == 18


def test_sn_matches_contrib_module():
    gross = 300000
    assert sn_employer(object_employer(gross, 30000, 6000)) == pytest.approx(social_tax(gross))


def test_sn_ip():
    assert sn_ip(0) == 2 * MRP
    assert sn_ip(3) == 5 * MRP
    assert sn_ip(2, farm_agri=True) == pytest.approx(1.2 * MRP)
    assert sn_ip(1, self_has_income=False) == MRP
    assert sn_ip(1, suspended=True) == MRP


def test_state_institution_carry():
    assert sn_state_institution(100, 30) == (70, 0)
    assert sn_state_institution(100, 130) == (0, 30)
    assert sn_state_institution(100, 0, carry_in=40) == (60, 0)


def test_deadlines():
    assert payment_deadline(date(2026, 1, 31)) == date(2026, 2, 25)
    assert payment_deadline(date(2026, 12, 31)) == date(2027, 1, 25)
    # было 15.11.2026 (воскресенье) без переноса; по норме срок исполнения налогового обязательства переносится на 16.11.2026 (НК ст. 64 п. 2 ч. 2; задание I7)
    assert return_deadline(date(2026, 9, 30)) == date(2026, 11, 16)


def test_a106_min_object_fork_r19():
    from nk.social.contrib import social_tax
    from nk.social.sn import object_employer
    assert round(social_tax(65000)) == round(0.06 * 14 * MRP)             # Б: 57 200 <= 60 550
    assert round(social_tax(65000, min_object='A'), 2) == 3432.0           # А: 65 000 > 60 550
    assert object_employer(65000, 6500, 1300, min_object='A') == 57200
    assert object_employer(65000, 6500, 1300) == 14 * MRP


def test_farm_payer_razvilka_r24():
    assert is_payer('farm_regime') is False
    assert is_payer('farm_regime', reading='B', activity_in_regime=False) is True
    assert is_payer('farm_regime', reading='B', activity_in_regime=True) is False


def test_a118_farm_other_activity_regime():
    assert is_payer('farm_regime', reading='B', activity_in_regime=False, activity_regime='simplified') is False
    assert is_payer('farm_regime', reading='B', activity_in_regime=False, activity_regime='general') is True
