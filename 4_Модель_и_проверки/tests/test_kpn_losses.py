import pytest
from nk.kpn.losses import (LOSS_KINDS, LossLedger, business_loss, compensate_same_kind, disposal_loss_by_kind,
                           merge_on_reorganization, split_on_reorganization)
from nk.kpn.core import LossBook


def test_ledger_ten_years_inclusive():
    L = LossLedger('business')
    L.add(2026, 100)
    assert L.compensate(2026, 50) == (50, 0)                  # в год убытка не применяется
    assert L.compensate(2036, 40) == (0, 40)                  # десятый период включительно
    assert L.compensate(2037, 40) == (40, 0)                  # одиннадцатый уже нет
    assert L.expired(2037) == 60


def test_oldest_first_and_matches_lossbook():
    L = LossLedger('business'); B = LossBook()
    for y, v in ((2020, 100), (2024, 50)):
        L.add(y, v); B.add(y, v)
    assert L.compensate(2026, 120) == B.apply(2026, 120)


def test_kinds_and_business_loss():
    assert len(LOSS_KINDS) == 5
    with pytest.raises(ValueError):
        LossLedger('x')
    assert business_loss(-300) == 300 and business_loss(100) == 0 and business_loss(-300, bank_subsidiary=True) == 0


def test_disposal_losses_and_same_kind():
    assert disposal_loss_by_kind({'land': [10, -40], 'shares': [5]}) == {'land': 30, 'shares': 0}
    assert compensate_same_kind(30, 20) == (20, 10) and compensate_same_kind(30, -5) == (0, 30)


def test_reorganization():
    parts = split_on_reorganization({2024: 100, 2025: 60}, [0.25, 0.75])
    assert parts[0] == {2024: 25, 2025: 15} and parts[1] == {2024: 75, 2025: 45}
    with pytest.raises(ValueError):
        split_on_reorganization({2024: 1}, [0.5, 0.4])
    assert merge_on_reorganization({2024: 10}, {2024: 5, 2025: 7}, government_decision=True) == {2024: 15, 2025: 7}
    assert merge_on_reorganization({}, {2024: 50_000_000}) == {}
    assert merge_on_reorganization({2024: 10}, {2024: 5}) == {2024: 10}
    assert merge_on_reorganization({2024: 10}, {2024: 5}, successor_index=None) == {}


def test_b10_hub_ip_loss_sunset():
    a = LossLedger('astana_hub_ip')
    a.add(2028, 100)
    a.add(2029, 100)
    assert a.losses == {2028: 100}
    b = LossLedger('business')
    b.add(2029, 100)
    assert b.losses == {2029: 100}


def test_v30_hub_ip_limitation_65():
    """НК ст. 343 п. 2, ст. 65 п. 2, 3: убыток участника Астана Хаб 2026 года компенсируется в 2027-2029 (три года), крупному до 2031 (пять лет)."""
    a = LossLedger('astana_hub_ip')
    a.add(2026, 100)
    assert a.compensate(2029, 50) == (0, 50)
    assert a.compensate(2030, 50) == (50, 0)
    assert a.expired(2030) == 50
    b = LossLedger('astana_hub_ip', large=True)
    b.add(2026, 100)
    assert b.compensate(2030, 50) == (0, 50)
    assert b.compensate(2032, 50) == (50, 0)
    c = LossLedger('astana_hub_ip', limitation_start='B')      # развилка Р-29: на год дольше
    c.add(2026, 100)
    assert c.compensate(2030, 10) == (0, 10)
    d = LossLedger('business')
    d.add(2026, 100)
    assert d.compensate(2036, 50) == (0, 50)


def test_ip_object_loss_st343_p1():
    """НК ст. 343 п. 1: убыток по объекту ИС = вычеты - (доход - уменьшения по ст. 255), не меньше нуля."""
    from nk.kpn.losses import ip_object_loss
    assert ip_object_loss(12_000_000, 10_000_000, 1_000_000) == 3_000_000
    assert ip_object_loss(8_000_000, 10_000_000) == 0


def test_ip_losses_per_object_st343_p2():
    """НК ст. 343 п. 2: убыток объекта А не уменьшает доход объекта Б; срок 3 года (5 при large) по ст. 65 п. 2."""
    from nk.kpn.losses import IpObjectLosses
    x = IpObjectLosses()
    x.add('A', 2026, 3_000_000)
    assert x.compensate('B', 2027, 5_000_000) == (5_000_000, 0.0)
    assert x.compensate('A', 2027, 5_000_000) == (2_000_000, 3_000_000)
    y = IpObjectLosses()
    y.add('A', 2026, 1_000_000)
    assert y.compensate('A', 2030, 1_000_000) == (1_000_000, 0.0)      # 2026+3 < 2030: срок истёк
    z = IpObjectLosses(large=True)
    z.add('A', 2026, 1_000_000)
    assert z.compensate('A', 2030, 1_000_000) == (0.0, 1_000_000)      # пять лет: 2027...2031
