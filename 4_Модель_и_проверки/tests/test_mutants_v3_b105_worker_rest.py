"""В3-105 п. 3: тесты по норме, убивающие выживших мутантов nk/ipn/worker.py (места 10, 18, 40, 50, 57, 61).
НК ст. 363 пп. 1) (шкала), ст. 403 (базовый вычет за календарный месяц), ст. 400 п. 1 пп. 17) и ст. 441 (уменьшение дохода).
Место 6 (LtE -> Lt в `taxable <= 0`) эквивалентно: при taxable = 0 обе ветки дают 0,0."""
import pytest
from nk.ipn.worker import ipn_scale, withhold_year, P

A = pytest.approx


def test_scale_small_positive_not_zeroed():
    """НК ст. 363 пп. 1): с 1 тенге налог 0,10 тг (10%), а не 0: порог «<= 0» не «<= 1»."""
    assert ipn_scale(1.0) == A(0.1, abs=1e-12)
    assert ipn_scale(0.0) == 0.0


def test_monthly_base_zero_income_month_exact():
    """НК ст. 403: месяц без дохода даёт базовый вычет 0 (не 0,001): min(месячный вычет, max(g - o - v, 0))."""
    r = withhold_year([0, 0], base_mode='monthly')
    assert r[0].deductions_cum == 0.0 and r[1].deductions_cum == 0.0


def test_monthly_base_not_applied_deduction_exact():
    """Без базового вычета (base_applied=False) в режиме «monthly» вычеты равны только ОПВ+ВОСМС: без прибавки 0,001."""
    r = withhold_year([100000], base_mode='monthly', base_applied=False)
    assert r[0].deductions_cum == A(12000.0, abs=1e-9)


def test_monthly_base_year_cap_reached():
    """НК ст. 403: за год базовый вычет не больше 12 x 30 МРП. 12 месяцев по 1 000 000: накопленный вычет месяца 12
    равен ОПВ+ВОСМС за год + 360 МРП, не больше (верх min не заменяется на max)."""
    r = withhold_year([1000000] * 12, base_mode='monthly')
    assert r[11].deductions_cum == A(12 * 120000.0 + 360 * P.mrp, abs=1e-6)
    r2 = withhold_year([200000] * 3 + [10000000] * 9, base_mode='monthly')
    soc = sum(x.opv + x.vosms for x in r2)
    assert r2[11].deductions_cum == A(soc + 360 * P.mrp, abs=1e-6)


def test_reductions_exact_by_month():
    """НК ст. 441 со ссылкой на ст. 439 п. 1: уменьшение месяца i берётся из monthly_reductions[i - 1], не меньше 0 и не больше
    дохода месяца; отрицательное и нулевое уменьшение ничего не отнимают (не 0,001)."""
    g = [1000000, 1000000, 1000000]
    base = withhold_year(g)
    r = withhold_year(g, monthly_reductions=[0, 400000, -50000])
    assert r[0].taxable_cum == A(base[0].taxable_cum, abs=1e-9)
    assert r[1].taxable_cum == A(base[1].taxable_cum - 400000, abs=1e-9)
    assert r[2].taxable_cum == A(base[2].taxable_cum - 400000, abs=1e-9)
    big = withhold_year(g, monthly_reductions=[5000000, 0, 0])
    assert big[0].taxable_cum == 0.0
    assert big[1].taxable_cum == A(base[1].taxable_cum - 1000000, abs=1e-9)
