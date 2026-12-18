"""Правки ядра p34: nk/regimes/core.py::unified_payment (НК ст. 820-823; Соцкодекс ст. 244, 251; закон об ОСМС ст. 28)."""
from datetime import date

import pytest

from nk.regimes.core import unified_payment as f

A = pytest.approx


def test_default_kept():
    # ст. 822 п. 1: 24,8% x 300 000 = 74 400
    r = f(300_000, 2026, (), 'A', 85000)
    assert r['total'] == A(74_400) and r['applies']
    assert r['withheld_from_worker'] == A(74_400 * (0.073 + 0.403 + 0.081))


@pytest.mark.parametrize('kw', [dict(worker_resident=False), dict(agent_eligible=False), dict(agent_chose_unified=False)])
def test_no_unified_payment(kw):
    # ст. 821 (нерезидент), ст. 820 п. 2 (круг агентов), ст. 820 п. 1 (выбран раздел 6): ЕП нет
    r = f(300_000, 2026, (), 'A', 85000, **kw)
    assert r['total'] == 0 and not r['applies'] and r['parts']['vosms'] == 0


def test_year_before_2026():
    with pytest.raises(ValueError):
        f(300_000, 2025, (), 'A', 85000)


def test_bad_variant():
    with pytest.raises(ValueError):
        f(300_000, 2026, (), 'X', 85000)


def test_remit_due():
    # ст. 823 п. 5: начисление в декабре 2026: 25.01.2027 (понедельник); в марте 2026: 25.04.2026 суббота -> 27.04.2026 (ст. 64 п. 2)
    assert f(300_000, period=(2026, 12))['remit_due'] == date(2027, 1, 25)
    assert f(300_000, period=(2026, 3))['remit_due'] == date(2026, 4, 27)


def test_medium_employer_vosms():
    # ОСМС ст. 28 п. 5-1: объект ВОСМС в ЕП только у микро- и малого предпринимательства
    assert f(300_000, employer_size='small')['parts']['vosms'] == A(74_400 * 0.081)
    # было: у среднего по умолчанию ВОСМС 0 ('none'); I11a: умолчание 'general': ВОСМС и ООСМС по общим нормам закона об ОСМС, вне ставки ЕП:
    # ВОСМС 2 % x 300 000 = 6 000 (ст. 28 п. 1, 5), ООСМС 3 % = 9 000 (ст. 27 п. 1, 2); 'none' оставлен прежним значением
    assert f(300_000, employer_size='medium')['parts']['vosms'] == A(6_000)
    assert f(300_000, employer_size='medium', medium_vosms='none')['parts']['vosms'] == 0
    assert f(300_000, employer_size='medium', medium_vosms='share')['parts']['vosms'] == A(74_400 * 0.081)


def test_variant_c_opvr_floor():
    # Соцкодекс ст. 251 п. 2 ч. 2: ОПВР от дохода не ниже 1 МЗП: 85 000 x 24,8% x 14,1% = 2 972,28
    assert f(50_000, 2026, (), 'C', 85000)['parts']['opvr'] == A(2_972.28)
    assert f(100_000, 2026, (), 'C', 85000)['parts']['opvr'] == A(100_000 * 0.248 * 0.141)


def test_variant_d_so():
    # Р-11 Г: СО не больше 7 МЗП x 4,5% = 26 775 (доход 1 000 000); Б: 595 000 x 24,8% x 18,1% = 26 708,36
    assert f(1_000_000, 2026, (), 'D', 85000)['parts']['so'] == A(26_775)
    assert f(1_000_000, 2026, (), 'B', 85000)['parts']['so'] == A(26_708.36)
    assert f(300_000, 2026, (), 'D', 85000)['total'] == A(74_400)          # ниже потолков как А
