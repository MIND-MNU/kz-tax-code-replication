from nk.nds.zero_rate import intl_carrier_leg_is_international as leg
from nk.nds.registration_window import turnover_before_registration as win


def test_r3_5_10_transit_middle_carrier():
    # НК ст. 468 п. 2: средний перевозчик (не до границы, не ввозил): A нет нулевой ставки, B есть
    assert leg(False, transit=True) is False
    assert leg(False, transit=True, transit_reading='B') is True
    assert leg(True, transit=True) is True
    assert leg(False, transit=False, transit_reading='B') is False


def test_r3_5_12_window():
    a = win(5_000_000, True, 'A')
    b = win(5_000_000, True, 'B')
    assert a == {'vat': 0.0, 'fine': 750_000.0} and b == {'vat': 800_000.0, 'fine': 0.0}
    assert win(5_000_000, False, 'B') == {'vat': 0.0, 'fine': 750_000.0}
