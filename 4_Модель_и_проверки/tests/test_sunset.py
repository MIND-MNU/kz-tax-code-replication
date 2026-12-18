from nk.core.sunset import SUNSET, sunset_active
from nk.kpn.non_income import CONDITIONS


def test_sunset_table():
    assert sunset_active('238/1/19', 2028) and not sunset_active('238/1/19', 2029)
    assert sunset_active('238/1/18', 2029) and not sunset_active('238/1/18', 2030)
    assert not sunset_active('337/2/13', 2027) and sunset_active('351/3/19', 2026)
    assert sunset_active('337/2/ч3', 2030) and not sunset_active('337/2/ч3', 2031)
    # было: ключ вне формата ('без срока') давал True; по норме ключ называет статью Кодекса (ст. 848 п. 2), опечатка: ValueError (пачка p06)
    assert sunset_active('474/2', 2100)
    assert len(SUNSET) >= 40


def test_condition_text_238_1_19():
    assert '01.01.2029' in CONDITIONS['238/1/19']


def test_337_2_4_sunset_wired():
    from nk.kpn.reduction_337 import securities_gain_reduction
    from nk.core.sunset import NOT_WIRED
    assert '337/2/4' not in NOT_WIRED
    assert securities_gain_reduction(100.0, 'holding_remuneration', year=2030) == 100.0
    assert securities_gain_reduction(100.0, 'holding_remuneration', year=2031) == 0.0
