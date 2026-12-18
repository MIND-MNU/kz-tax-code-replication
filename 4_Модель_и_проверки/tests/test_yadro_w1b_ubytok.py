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


# --- перенос убытка прошлых лет (НК ст. 339 п. 1, sources/nk/st_0339.txt:2; ИП общего режима: ст. 393 п. 1, sources/nk/st_0393.txt:7) ---

def test_ubytok_subekt_47():
    # Субъект 47: прибыль 667 118 007, убыток прошлых лет 481 278 316: КПН 0,2 x (667 118 007 - 481 278 316) = 37 167 938,2 (было 133 423 601,4)
    r = next(run.subjects().set_index('subject_id').loc[[47]].reset_index().itertuples())
    b = run.subject_burden(r)
    assert b['tax:КПН'] == pytest.approx(37_167_938.2)
    # дивиденды из чистой прибыли (прибыль минус КПН), убыток прошлых лет её не уменьшает: 0,05 x (667 118 007 - 37 167 938,2) = 31 497 503,44
    assert b['tax:ИПН с дивидендов'] == pytest.approx(31_497_503.44)


def test_ubytok_bolshe_pribyli():
    # убыток 5 000 000 больше прибыли 3 000 000: КПН 0 (компенсируется в пределах налогооблагаемого дохода), дивиденды 0,05 x 3 000 000 = 150 000
    b = run.subject_burden(_row(type='too_general_small', turnover=12_000_000, wage_bill=0, profit_before_tax=3_000_000, employees=0).
                           _replace(loss_prior_periods=5_000_000.0))
    assert b['tax:КПН'] == 0.0
    assert b['tax:ИПН с дивидендов'] == pytest.approx(150_000)


def test_ubytok_ip_general():
    # ИП общего режима, прибыль 3 000 000, убыток 1 000 000: ИПН 10 % x (3 000 000 - 1 000 000 - ОПВ 300 000 - ВОСМС 71 400 - базовый вычет 1 557 000) = 7 160
    # (НК ст. 393 п. 1, ст. 411 п. 2; без убытка 107 160, строка карточки «совпало»)
    r = _row(type='ip_general', turnover=12_000_000, wage_bill=0, profit_before_tax=3_000_000, employees=0)
    assert run.subject_burden(r)['tax:ИПН'] == pytest.approx(107_160)
    assert run.subject_burden(r._replace(loss_prior_periods=1_000_000.0))['tax:ИПН'] == pytest.approx(7_160)


def test_ubytok_vat_pop():
    from nk import vat_pop
    s, cand = vat_pop.analyse()
    c = cand[cand.loss_prior_periods > 0]
    assert len(c) > 0
    for r in c.itertuples():
        rate = 0.20 if r.type.startswith('too') else 0.10     # НК ст. 357 п. 2 пп. 5), ст. 363 пп. 4)
        assert r.income_tax_general == pytest.approx(rate * max(r.profit_before_tax - r.loss_prior_periods, 0.0))


