"""В4-57 (аудит 3, запуск 83): обе ветки развилок Р3.9-98, Р3.9-170, Р3.9-178, Р3.9-114, Р3.9-82."""
from datetime import date

from nk.eaeu.vat import tolling_deadline_exceeded
from nk.ipn.agent_source import reduction_vocational
from nk.kpn.losses import LossLedger
from nk.subsoil.in_kind import year_settlement_due
from nk.transition import vat_credit_car


def test_r98_vocational():
    assert reduction_vocational(80_000) == reduction_vocational(80_000, reading_98='B') == 51_900
    assert reduction_vocational(80_000, reading_98='A') == 0.0
    assert reduction_vocational(51_900, reading_98='A') == reduction_vocational(51_900) == 51_900


def test_r170_settlement_due():
    assert year_settlement_due(2026) == year_settlement_due(2026, reading_170='B') == date(2027, 4, 12)   # 10.04.2027 суббота
    assert year_settlement_due(2028) == date(2029, 4, 10)
    assert year_settlement_due(2028, reading_170='B') == date(2029, 4, 12)                               # 31.03.2029 суббота


def test_r178_car():
    # умолчание Б (прежнее поведение, буквальный текст ст. 832: период «с 1 января 2026 года» без верхней границы); А включается переключателем
    assert vat_credit_car(date(2026, 5, 1)) and vat_credit_car(date(2026, 5, 1), reading_178='A')
    assert vat_credit_car(date(2027, 3, 15)) and vat_credit_car(date(2027, 3, 15), reading_178='B')
    assert not vat_credit_car(date(2027, 3, 15), reading_178='A')
    assert not vat_credit_car(date(2025, 12, 31)) and not vat_credit_car(date(2025, 12, 31), reading_178='A')
    assert not vat_credit_car(date(2026, 5, 1), year=2027) and not vat_credit_car(date(2026, 5, 1), year=2027, reading_178='A')


def test_r114_tolling():
    assert not tolling_deadline_exceeded(23.5, months_since_shipment=24.4)
    assert tolling_deadline_exceeded(23.5, months_since_shipment=24.4, reading_114='B')
    assert tolling_deadline_exceeded(23.5, months_since_shipment=24.4, direction='export')
    assert tolling_deadline_exceeded(24.1) and not tolling_deadline_exceeded(24)


def test_r82_hub_loss():
    for r, exp in (('B', (0.0, 30_000_000)), ('A', (30_000_000, 0.0))):
        led = LossLedger('astana_hub_ip')
        led.add(2028, 50_000_000)
        assert led.compensate(2029, 30_000_000, reading_82=r) == exp
    led = LossLedger('astana_hub_ip')
    led.add(2027, 10_000_000)
    assert led.compensate(2028, 30_000_000, reading_82='A') == (20_000_000, 10_000_000)


def test_r82_by_object():
    from nk.kpn.losses import IpObjectLosses
    for r, exp in (('B', (0.0, 30_000_000)), ('A', (30_000_000, 0.0))):
        ip = IpObjectLosses()
        ip.add('patent1', 2028, 50_000_000)
        assert ip.compensate('patent1', 2029, 30_000_000, reading_82=r) == exp
