"""Правки ядра p34: nk/regimes/core.py::self_employed_month (НК ст. 715, 718, 720, 721; Соцкодекс ст. 101-1, 102-1)."""
from datetime import date

import pytest

from nk.regimes.core import self_employed_month as f

A = pytest.approx


def test_default_kept():
    # доход 1 000 000: ОПВ 10 000 + ОПВР 10 000 + СО 1% x min(1 000 000, 7 x 85 000) = 5 950 + ОСМС 10 000 = 35 950
    r = f(1_000_000)
    assert r['eligible'] and r['total'] == A(35_950)


def test_platform_income_paid_by_operator():
    # НК ст. 720 п. 2 ч. 3, Соцкодекс ст. 101-1 п. 2, ст. 102-1 п. 1: весь доход через платформу: самозанятый сам не платит
    assert f(1_000_000, platform_income=1_000_000)['total'] == A(0)
    # половина через платформу: 1% x 500 000 x 3 + 1% x min(500 000, 595 000) = 20 000
    assert f(1_000_000, platform_income=500_000)['total'] == A(20_000)


@pytest.mark.parametrize('kw', [dict(is_ip=True), dict(citizen_or_kandas=False), dict(activity_allowed=False), dict(uses_employees=True)])
def test_not_self_employed(kw):
    # НК ст. 718 п. 2 (вводная часть, пп. 1), 2)), ст. 715 п. 1: режим недоступен
    r = f(1_000_000, **kw)
    assert r['eligible'] is False and r['total'] is None


def test_due_dates():
    # ст. 720 п. 4: за январь 2026 не позднее 25.02.2026 (среда)
    r = f(1_000_000, period=(2026, 1))
    assert r['ipn_due'] == date(2026, 2, 25) and r['social_due'] == date(2026, 2, 25)
    # за март 2026: 25.04.2026 суббота, перенос на понедельник 27.04.2026 (НК ст. 64 п. 2)
    r = f(1_000_000, period=(2026, 3))
    # social_due: было 25.04.2026 без переноса (умолчание I7 'A'); с I9 перенос по умолчанию (развилка Р3.9-К22, решение владельца 10.12.2026: закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется, задание I9)
    assert r['ipn_due'] == date(2026, 4, 27) and r['social_due'] == date(2026, 4, 27)
    assert f(1_000_000, period=(2026, 12))['social_due'] == date(2027, 1, 25)
