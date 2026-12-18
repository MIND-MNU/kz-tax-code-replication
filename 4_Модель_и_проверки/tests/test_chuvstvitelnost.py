import pytest
from nk import total
from nk.analysis.chuvstvitelnost import worker_total, ip_simpl_total, run, wage_deciles


@pytest.mark.parametrize('g', [85_000, 150_000, 330_000, 600_000, 1_000_000, 5_000_000, 9_000_000])
def test_worker_total_matches_nk(g):
    assert abs(worker_total(g) - total.worker(g)['total']) < 1.0


@pytest.mark.parametrize('inc', [5e6, 40e6, 200e6])
def test_ip_simpl_matches_nk(inc):
    assert abs(ip_simpl_total(inc) - total.ip_simplified([inc / 12] * 12)['total']) < 1.0


def test_run_ranking_and_zero_params():
    d = run()
    w = d[d.block == 'W'].set_index('param')
    assert w.total_pct.abs().idxmax() == 'opv_rate'
    assert w.loc['rate_high', 'total_pct'] == 0 and w.loc['opv_cap_mzp', 'total_pct'] == 0
    assert len(wage_deciles()) == 10


def test_ip_general_and_too_formulas_match_total():
    # Е3-14: явные формулы блоков G (ИП на ОУР) и T (ТОО на общем режиме) совпадают с nk.total до 1 тг
    from nk import total
    from nk.analysis import chuvstvitelnost as c
    for pr in (3e6, 20e6, 60e6, 400e6, 2e9):
        assert abs(c.ip_general_total(pr) - total.ip_general(pr)['total']) < 1
    for pr in (1e7, 1e8, 5e10):
        assert abs(c.too_general_total(pr) - total.too_general(pr, 0.0)['total']) < 1


def test_self_employed_formula_matches_total():
    from nk import total
    from nk.analysis import chuvstvitelnost as c
    for m in (50_000, 500_000, 1_295_000):
        assert abs(c.self_employed_total(12 * m) - total.self_employed(m)['total']) < 1


def test_blocks_v_u_e_h_limits_e3_14():
    from nk.analysis import chuvstvitelnost as C
    d = C.run()
    assert set(d.block) >= {'V', 'U', 'E', 'H'}
    v = d[(d.block == 'V') & (d.param == 'vat_rate')].iloc[0]
    assert abs(v.total_pct - 10.0) < 1e-9
    e = d[(d.block == 'E') & (d.param == 'simpl_rate')].iloc[0]
    assert abs(e.total_pct - 10.0) < 1e-9
    h = d[(d.block == 'H') & (d.param == 'scale_rate')].iloc[0]
    assert abs(h.total_pct - 10.0) < 1e-6
    lim = C.limits().set_index('norm')
    assert lim.loc['НК ст. 718 п. 2 пп. 3)', 'subjects_between'] == 10 and lim.loc['НК ст. 723 п. 1 пп. 1)', 'subjects_between'] == 2
    assert lim.loc['НК ст. 99 п. 4 пп. 2), ст. 101', 'subjects_between'] == 3


def test_farm_and_hh_transport_land_e3_26():
    """Е3-26: формула КФХ совпадает с nk/run.py::subject_burden (ИПН 0,5% + ОПВ, СО, ВОСМС за себя); блок H2 сходится с v3_nagruzka (assert внутри)."""
    import pandas as pd
    from nk.analysis import chuvstvitelnost as C
    from nk import run as run1
    s = pd.read_csv(C.ROOT / 'data/population/subjects.csv')
    for r in s[s.type == 'farm'].head(8).itertuples():
        t = run1.subject_burden(r)['total']
        assert abs(C.farm_total(r.turnover, wage_bill=r.wage_bill, employees=r.employees) - t) < 1
    d = C.run()
    assert set(d.block) >= {'F', 'H2'}
    # было 0,637 (без платежей работодателя), по норме КФХ платит ОПВР, СО, ООСМС за работников (НК ст. 731 п. 2; задание I7): доля ИПН КФХ в итоге меньше
    assert abs(d[(d.block == 'F') & (d.param == 'farm_rate')].iloc[0].total_pct - 0.485) < 0.01
    m = d[(d.block == 'H2') & (d.param == 'mrp')].iloc[0]
    assert 9.0 < m.total_pct < 10.0      # надбавка ст. 565 п. 4 (7 тг за куб. см) от МРП не зависит
