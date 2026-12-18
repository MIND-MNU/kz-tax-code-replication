"""Пункт 11.7: полная нагрузка 5000 субъектов (nk/analysis/nagruzka.py)."""
import numpy as np
import pandas as pd
import pytest
from nk.analysis import nagruzka as ng


@pytest.fixture(scope='module')
def df():
    return ng.build()


def test_size_and_kinds(df):
    assert len(df) == 5000
    assert (df.kind == 'hh').sum() == 3200 and (df.kind == 'subj').sum() == 1800
    assert not df.excise_included.any()          # акцизы через потребление не включены: нет объёмов


def test_sums(df):
    ok = df.total_direct.notna()
    assert np.allclose(df.w1_total[ok] + df.w2_total[ok], df.total_direct[ok])
    assert np.allclose(df.total_with_vat[ok], df.total_direct[ok] + df.vat_consumption[ok])
    cols = [c for c in df.columns if c.startswith('tax:')]
    assert np.allclose(df[cols].sum(axis=1)[ok], df.w1_total[ok])
    neg = df[ok & (df.total_direct < 0)]
    assert (neg['tax:НДС к уплате'] < 0).all()     # отрицательна только сумма НДС к возмещению


def test_vat_consumption_assumption(df):
    h = df[(df.kind == 'hh') & (df.econ_income > 0)].iloc[0]
    net = max(h.econ_income - (h.total_direct - h.employer_side), 0)   # Е3-6: без налогов нанимателя
    assert h.vat_consumption == pytest.approx(net * ng.CONSUMPTION_SHARE * ng.TAXABLE_CONSUMPTION_SHARE * 0.16 / 1.16)
    assert (df[df.kind == 'subj'].vat_consumption == 0).all()


def test_regime_forced_over_limits(df):
    f = df[(df.kind == 'subj') & (df.regime_forced == True)]
    assert len(f) > 20 and set(f.unit_type) <= {'ip_simplified', 'ip_general', 'too_general_small'}
    assert not (df.get('ineligible', False) == True).any()


def test_employer_side_and_inv3():
    import pandas as pd
    from nk.analysis import awkward
    def hh(**kw):
        g = pd.DataFrame(awkward._hh_base(0, [dict(status='worker', income_month=1000000.0, **kw)], children=0))[awkward.HH_COLS + list(awkward.EXTRA_HH)]
        return ng.household_row(0, g)
    a = hh()
    assert a['employer_side'] > 0 and a['labour_cost'] == a['econ_income'] + a['employer_side']
    b, c = hh(disability_group='inv3'), hh(disability_group='other')
    assert b['total_direct'] < c['total_direct'] < a['total_direct']      # Е3-2: НК ст. 404 п. 1 пп. 2) 882 МРП; inv3 ещё без ОСМС (В3-17 п. 9)
    assert a['total_direct'] - c['total_direct'] == pytest.approx(0.1 * 882 * 4325)
    assert c['total_direct'] - b['total_direct'] == pytest.approx(561_600)   # ВОСМС 240 000 + ООСМС 360 000 - рост ИПН 24 000 - рост СН 14 400 (inv3 без ОСМС)


def test_scholarship_assumption():
    """В3-20 п. 1: допущение о стипендиях записано, сумма и число членов сходятся с популяцией."""
    import pathlib
    import pandas as pd
    root = pathlib.Path(__file__).resolve().parents[1]
    h = pd.concat([pd.read_csv(root / "data/population/households.csv"), pd.read_csv(root / "data/population/awkward_households.csv")])
    assert int((h.scholarship_year > 0).sum()) == 183 and round(float(h.scholarship_year.sum())) == 127_202_544
    assert round(0.10 * 127_202_544) == 12_720_254
    for rel in ("data/population/README.md", "reports/v3/raspredelenie.md", "nk/analysis/nagruzka.py"):
        t = (root / rel).read_text(encoding="utf8")
        assert "127 202 544" in t and "12 720 254" in t and "434 пп. 1)" in t, rel
