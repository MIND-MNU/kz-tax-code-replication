"""Б-28 п. 1: перечень долей ЕП, снимаемых за работников с ОСМС за счёт государства (НК ст. 822 п. 1 абз. 2)."""
import pytest
from nk.regimes.core import unified_osms_exempt, unified_payment


def test_vosms_always_oosms_by_subpoint():
    for sp in (1, 5, 7, 11, 12, 13):
        assert unified_osms_exempt(sp, 'A') == ('vosms', 'oosms') == unified_osms_exempt(sp, 'B')
    assert unified_osms_exempt(8, 'A') == ('vosms', 'oosms')
    assert unified_osms_exempt(9, 'B') == ('vosms',)
    assert unified_osms_exempt(3, 'A') == ('vosms',)   # не в списке ст. 822 и ст. 27 п. 3 пп. 1)


def test_example_300000_sub8():
    a = unified_payment(300_000.0, 2026, exempt=unified_osms_exempt(8, 'A'))['total']
    b = unified_payment(300_000.0, 2026, exempt=unified_osms_exempt(8, 'B'))['total']
    assert a == pytest.approx(59371.2) and b == pytest.approx(68373.6)
    assert b - a == pytest.approx(300_000 * 0.248 * 0.121)   # 9 002,4 тг ООСМС
    assert round(300_000 * 0.03) == 9000                      # ст. 27 п. 1 у обычного работодателя


def test_bad_args():
    with pytest.raises(ValueError):
        unified_osms_exempt(99)
    with pytest.raises(ValueError):
        unified_osms_exempt(1, 'C')
