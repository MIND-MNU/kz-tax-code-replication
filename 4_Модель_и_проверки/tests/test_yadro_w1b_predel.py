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


# --- предел упрощённой декларации (НК ст. 723 п. 1 пп. 1), sources/nk/st_0723.txt:3) ---

def test_predel_uproshchenki():
    # «не превышает 600 000-кратный размер МРП»: 600 000 x 4 325 = 2 595 000 000; ровно предел: 4 % = 103 800 000 (строка карточки «совпало»)
    r = _row(type='ip_simplified', turnover=2_595_000_000, wage_bill=0, profit_before_tax=0, employees=0)
    assert run.subject_burden(r)['tax:ИПН (упрощёнка)'] == pytest.approx(103_800_000)
    with pytest.raises(ValueError, match='723'):
        run.subject_burden(r._replace(turnover=2_595_000_001))
    with pytest.raises(ValueError, match='723'):
        run.subject_burden(_row(type='too_simplified', turnover=3_000_000_000, wage_bill=0, profit_before_tax=0, employees=0))


def test_predel_subject_row(pop):
    # subject_row сначала переводит такой субъект на общеустановленный порядок (normalise_subject), а прямой ValueError ловит
    rr = ng.subject_row(next(pop.iloc[[1013]].itertuples()))
    assert rr['regime_forced'] and rr['unit_type'] == 'ip_general' and not rr['ineligible']
    r = _row(type='too_simplified', turnover=3_000_000_000, wage_bill=0, profit_before_tax=0, employees=0)
    assert run.subject_burden(ng.normalise_subject(r))['tax:КПН'] >= 0.0
    assert math.isfinite(ng.subject_row(r)['w1_total'])
