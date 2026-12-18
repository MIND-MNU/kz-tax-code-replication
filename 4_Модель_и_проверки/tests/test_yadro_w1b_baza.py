"""Задание W1-B: платежи работодателя с фонда оплаты труда в главном прогоне (nk/run.py::subject_burden), перенос убытка прошлых лет,
база подоходного налога до или после платежей работодателя (PROFIT_BASIS), предел упрощённой декларации. Записи: docs/v5/yadro/w1b_platezhi_rabotodatelya.md.
Ожидаемые числа посчитаны по норме вручную (формула в комментарии), а не вызовом той же функции."""
import math
import pytest
from nk import run
from nk.analysis import nagruzka as ng
from nk.analysis import poisk


def _row(**kw):
    return next(run.subjects().head(1).assign(loss_prior_periods=0.0, **kw).itertuples())


@pytest.fixture(scope='module')
def pop():
    h, s = ng.load_population()
    return s.reset_index(drop=True)


# --- база подоходного налога до или после платежей работодателя (НК ст. 258 п. 6, ст. 272 п. 1; ИП: ст. 393 п. 2) ---

def test_profit_basis_too_general():
    r = _row(type='too_general_small', turnover=12_000_000, wage_bill=2_400_000, profit_before_tax=3_000_000, employees=2)
    b = run.subject_burden(r)
    # 'after' (по умолчанию): КПН 600 000 + дивиденды 120 000
    assert b['income_tax_after'] == pytest.approx(720_000)
    # 'before': база КПН 3 000 000 - (ОПВР + СО + ООСМС + СН) 390 720 = 2 609 280, КПН 521 856; дивиденды 0,05 x (2 609 280 - 521 856) = 104 371,2
    assert b['income_tax_before'] == pytest.approx(521_856 + 104_371.2)
    assert b['total'] == pytest.approx(720_000 + 390_720)          # итог по умолчанию прежний
    assert b['total_before'] == pytest.approx(521_856 + 104_371.2 + 390_720)
    bb = run.subject_burden(r, profit_basis='before')
    assert bb['tax:КПН'] == pytest.approx(521_856)
    assert bb['total'] == pytest.approx(b['total_before'])


def test_profit_basis_ip_general():
    # ИП ОУР, прибыль 3 000 000, 2 работника: 'before': 3 000 000 - ОПВР, СО, ООСМС 264 000 - СН (2 + 2) x 4 325 x 12 = 207 600 - ОПВ 300 000 - ВОСМС 71 400
    # - базовый вычет 1 557 000 = 600 000, ИПН 60 000; 'after' 107 160
    r = _row(type='ip_general', turnover=12_000_000, wage_bill=2_400_000, profit_before_tax=3_000_000, employees=2)
    b = run.subject_burden(r)
    assert b['income_tax_after'] == pytest.approx(107_160)
    assert b['income_tax_before'] == pytest.approx(60_000)
    assert b['tax:ОПВ за себя'] == run.subject_burden(r, profit_basis='before')['tax:ОПВ за себя']   # взносы за себя от развилки не зависят


def test_profit_basis_v_subject_row(pop):
    rr = ng.subject_row(next(pop.iloc[[1]].itertuples()))
    assert rr['income_tax_after'] == pytest.approx(3529212.0 + 705842.4)
    assert rr['income_tax_before'] < rr['income_tax_after']
    assert rr['w1_total_before'] == pytest.approx(rr['w1_total'] - rr['income_tax_after'] + rr['income_tax_before'])
    with pytest.raises(ValueError):
        run.subject_burden(_row(type='too_general_small'), profit_basis='middle')


