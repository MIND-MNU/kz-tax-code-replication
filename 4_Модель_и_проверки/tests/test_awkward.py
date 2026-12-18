"""Пункт 11.6: «неудобные» субъекты (nk/analysis/awkward.py)."""
import pandas as pd
from nk import run as run1
from nk.analysis import awkward
from nk.population.generator import households, subjects
from nk.population.targeted import MRP


def test_counts_and_total():
    h, s = awkward.awkward_households(), awkward.awkward_subjects()
    assert h.hh_id.nunique() + len(s) == 2000
    assert len(households().hh_id.unique()) + 1000 + 2000 == 5000
    assert set(h.archetype) == set(awkward.HH_ARCH) and set(s.archetype) == set(awkward.SUBJ_ARCH)


def test_deterministic_and_base_unchanged():
    assert awkward.awkward_households().equals(awkward.awkward_households())
    base = pd.read_csv(awkward.ROOT / 'data/population/subjects.csv')
    assert len(base) == 1000 and awkward.awkward_subjects().subject_id.min() == 1000


def test_thresholds_from_norms():
    s = awkward.awkward_subjects()
    a = s[s.archetype == 'ip_simplified_limit'].turnover
    assert (a == round(600000 * MRP)).any() and (a > 600000 * MRP).any() and (a < 600000 * MRP).any()
    h = awkward.awkward_households()
    se = h[h.archetype == 'self_employed_threshold'].income_month
    assert (se == round(300 * MRP)).any()


def test_burden_runs_on_all_rows():
    h = awkward.awkward_households()
    for r in h.itertuples():
        b = run1.person_burden(r)
        assert b['total'] >= 0
    bad = 0
    for r in awkward.awkward_subjects().itertuples():
        try:
            run1.subject_burden(r)
        except ValueError:
            # самозанятый выше 300 МРП в месяц не вправе применять режим (НК ст. 718 п. 2 пп. 3)): модель отказывает, это ожидаемо
            # W1-B: было: ip_simplified и too_simplified выше 600 000 МРП молча получали 4 % со всего оборота; по норме режим недоступен (НК ст. 723 п. 1 пп. 1)),
            # subject_burden отказывает (subject_row до вызова переводит такие строки на общеустановленный порядок)
            assert (r.type == 'self_employed' and r.turnover / 12 > 300 * MRP) or (r.type in ('ip_simplified', 'too_simplified') and r.turnover > 600000 * MRP)
            bad += 1
    assert bad > 0


def test_carriers_cross_threshold():
    """Е3-1: у каждого носителя порога предельная нагрузка ниже порога отличается от предельной выше порога (пробы ±1 МРП базы)."""
    from nk.analysis import nagruzka as ng
    from nk.population.targeted import MRP as M
    for code in awkward.CARRIERS:
        tot = {}
        for d in (-M, 0, M):
            row = awkward.carrier_row(code, d)
            g = pd.DataFrame(awkward._hh_base(0, [row], children=0))[awkward.HH_COLS + list(awkward.EXTRA_HH)]
            tot[d] = ng.household_row(0, g)['total_direct']
        below, above = tot[0] - tot[-M], tot[M] - tot[0]
        assert abs(above - below) > 1.0, (code, below, above)


def test_threshold_income_uses_carriers():
    h = awkward.awkward_households()
    x = h[h.archetype == 'threshold_income']
    assert set(x.side_status) <= set(awkward.CARRIERS) and len(set(x.side_status)) >= 7


def test_opvr_floor_carrier():
    # Е3-7: Соцкодекс ст. 251 ч. 2: база ОПВР не менее МЗП; носитель на доходе МЗП +- 1 МРП
    from nk.social.contrib import opvr
    below = awkward.carrier_row('opvr_floor', -4325)['income_month']
    at = awkward.carrier_row('opvr_floor', 0)['income_month']
    assert at == 85000 and below == 85000 - 4325
    assert opvr(below) == opvr(at)         # ниже пола база поднимается до МЗП: ОПВР не меняется
    assert opvr(at + 4325) > opvr(at)


def test_predelnye_top_component_by_abs():
    # Е3-8: при падении налога top_component берётся по наибольшему модулю приращения, а не произвольный нулевой компонент
    import pandas as pd
    d = pd.read_csv('data/results/v3_predelnye.csv')
    fall = d[d.delta_tax < -1e-6]
    assert len(fall) > 0 and (fall.top_delta < 0).all()
