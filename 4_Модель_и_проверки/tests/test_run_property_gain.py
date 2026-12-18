from types import SimpleNamespace as N
from nk import run as R


def _row(**kw):
    d = dict(status='worker', income_month=400_000, property_gain=40_000_000, property_held_years=0.5, dividends_year=0, disability_group=None)
    d.update(kw)
    return N(**d)


def test_worker_property_gain_in_aggregate_income_e3_31():
    """Е3-31: зарплата 400 000 в месяц и доход от продажи жилья 40 000 000 (выше 8 500 МРП): ИПН к уплате 4 295 225, а не 4 161 875 по шкале к одной продаже."""
    for v in ('A', 'B'):
        R.IPN_R6 = v
        assert R.person_burden(_row())['tax:ИПН имущ. доход'] == 4_295_225.0
    R.IPN_R6 = 'B'


def test_non_worker_property_gain_scale_alone():
    from nk.ipn.worker import ipn_scale
    assert R.person_burden(_row(status='ip_simplified'))['tax:ИПН имущ. доход'] == ipn_scale(40_000_000)


def test_variant_a_below_threshold_matches_b_g3_18():
    """Г3-18 п. 1 (hh 1620): зарплата 928 101 в месяц, продажа 7 565 367 (всего 18,7 млн, ниже 36 762 500): ИПН с продажи: вариант А 756 536,70 (10%), вариант Б 1 045 883,24."""
    out = {}
    for v in ('A', 'B'):
        R.IPN_R6 = v
        out[v] = R.person_burden(_row(income_month=928_101, property_gain=7_565_367))['tax:ИПН имущ. доход']
    R.IPN_R6 = 'B'
    assert round(out['A'], 2) == 756_536.70      # вариант А: 10% продажи, как до Е3-31 (разность с прежним счётом 0)
    assert round(out['B'], 2) == 1_045_883.24    # вариант Б: совокупный доход без вычетов ниже порога, минус удержанный агентом налог
