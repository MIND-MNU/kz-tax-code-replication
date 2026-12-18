"""В3-12 (запуск 35, исполнитель 7): сетки для имущества юрлиц (НК ст. 592, 593, 596) по месяцам и ставке при аренде.
Закреплено то, что написано в тексте: корректировка текущих платежей при поступлении (выбытии) идёт в срок после месяца события;
ставка 0,1% у перечневого объекта при сдаче в аренду становится 1,5% (ст. 592 п. 4), кроме перечня без штрафа (NO_RENT_PENALTY).
Скачок 0,1% -> 1,5% при сдаче в аренду кандидат для аудита (docs/v3/svoystva.md), не записан как ошибка кода."""
import pytest

from nk.property.legal import current_payments, rate, LOW_RATE_KINDS, NO_RENT_PENALTY

BASE, R = 100_000_000.0, 0.015


@pytest.mark.parametrize('m', range(1, 11))
@pytest.mark.parametrize('v', [5_000_000.0, 13_000_000.0])
def test_addition_within_year_adds_pro_rata_months(m, v):
    """ст. 596 п. 2 ч. 2 (Б2-13): поступление в месяц m до 10 месяца увеличивает платежи года на r x v / 13 x (13 - m)."""
    assert sum(current_payments(BASE, R, additions=[(m, v)])) == pytest.approx(BASE * R + R * v / 13 * (13 - m))


@pytest.mark.parametrize('m', range(1, 11))
def test_disposal_within_year_reduces_pro_rata_months(m):
    v = 13_000_000.0
    assert sum(current_payments(BASE, R, disposals=[(m, v)])) == pytest.approx(BASE * R - R * v / 13 * (13 - m))


@pytest.mark.parametrize('m', [11, 12])
def test_late_year_events_carry_to_next_year(m):
    """поступление или выбытие в ноябре и декабре: корректировка идёт с первого срока следующего года, в году платежи = база x ставка."""
    assert sum(current_payments(BASE, R, additions=[(m, 13_000_000.0)])) == pytest.approx(BASE * R)
    assert sum(current_payments(BASE, R, disposals=[(m, 13_000_000.0)])) == pytest.approx(BASE * R)


def test_no_events_four_equal_shares():
    assert current_payments(BASE, R) == [BASE * R / 4] * 4


def test_leased_low_rate_object_jumps_to_1_5_percent_by_text():
    """ст. 592 п. 4: объект перечня п. 3 (кроме пп. 1), 2), 3)) при аренде, пользовании: 1,5%. Перечень без штрафа: NO_RENT_PENALTY."""
    for kind in sorted(set(LOW_RATE_KINDS) - set(NO_RENT_PENALTY)):
        assert rate({kind}) == pytest.approx(0.001), kind
        assert rate({kind}, leases_out=True) == pytest.approx(0.015), kind
    for kind in NO_RENT_PENALTY:
        assert rate({kind}, leases_out=True) == pytest.approx(0.001), kind
