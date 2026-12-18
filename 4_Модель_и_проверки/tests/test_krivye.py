"""Пункт 11.46: кривые ставок по видам (nk/analysis/krivye.py)."""
import pandas as pd
from nk.analysis import krivye as kv


def test_curves_and_cliffs():
    df = pd.read_csv(kv.ROOT / 'data/results/v3_krivye.csv')
    assert set(df.kind) >= {'worker', 'ip_simplified', 'ip_general', 'self_employed', 'farm', 'too_simplified', 'too_general_small'}
    assert (df.income > 0).all() and (df.tax >= 0).all()
    c = kv.cliffs(df)
    # было: обрывы у ip_general (порог НДС: 43,1 -> 45,3 млн, налог +2,69 млн, предельная 1,19), self_employed, too_simplified; после правок ядра
    # (docs/v5/yadro/w1a_nds_eksport.md: экспорт по нулевой ставке; w1b_platezhi_rabotodatelya.md) и пересборки v3_krivye.csv (R1,
    # docs/v5/yadro/r1_peresborka.md) скачок ip_general на пороге +0,34 млн (предельная 0,15), обрыва нет: состав снят с данных
    assert {'self_employed', 'too_simplified'} <= set(c.kind) and 'ip_general' not in set(c.kind)
    w = df[df.kind == 'worker']
    assert w.marginal.max() <= 0.40            # у работника нет скачков, только шкала
    assert (kv.IMG / 'v3_krivye_effektivnaya.png').exists() and (kv.IMG / 'v3_krivye_predelnaya.png').exists()


def test_component_steps_caps_per_worker():
    """Б3-35: ступени предельной ставки ТОО это минимумы и потолки социальных платежей на работника (85 000; 595 000 объекта СО; 3 400 000; 4 250 000 тг в месяц)."""
    d, w, r = kv.component_steps('too_general_medium')
    assert abs(w - 297671) < 2 and r.employees == 49
    cap = d[(d.component == 'tax:ОПВР (работодатель)') & (d.k > 14)]
    assert len(cap) == 1 and cap.marginal_after.iloc[0] == 0.0 and 4_250_000 < cap.wage_per_worker_month.iloc[0] < 4_600_000
    so = d[(d.component == 'tax:СО (работодатель)') & (d.k > 2)]
    assert so.marginal_after.iloc[-1] == 0.0 and 661_111 < so.wage_per_worker_month.iloc[0] < 720_000


def test_b3_43_fine_steps_and_blur():
    """Б3-43: ступени ООСМС среднего ТОО (k 11,42), дивиденды крупного (k 9,13), размытие крупной сеткой = взвешенное среднее."""
    for kind, ook, divk in (('too_general_medium', 11.42, 9.04), ('too_general_large', 11.33, 9.13)):
        fs, nodes, df, r = kv.fine_steps(kind)
        assert abs(nodes['ООСМС 40 МЗП'] - ook) < 0.01
        oo = fs[(fs.component == 'tax:ООСМС (работодатель)') & (fs.k > 11)]
        assert len(oo) >= 1 and abs(oo.k.iloc[-1] - ook) < 0.03 and oo.marginal_after.iloc[-1] == 0.0
        dv = fs[fs.component == 'tax:ИПН с дивидендов']
        assert abs(dv.k.iloc[-1] - divk) < 0.03
        # узел дивидендов: прибыль после КПН x k = 230 000 МРП
        prof = r.profit_before_tax * 0.8
        assert abs(994_750_000 / prof - divk) < 0.03
        lo, hi, f, mb, ma, pred, got = kv.coarse_blur(kind, nodes['ООСМС 40 МЗП'], '')
        assert abs(pred - got) < 0.0003
    # крупное ТОО, отрезок k 9,05-9,52 содержит узел дивидендов: предельная между до и после
    lo, hi, f, mb, ma, pred, got = kv.coarse_blur('too_general_large', 9.13, '')
    assert mb <= got <= ma + 1e-9 and abs(pred - got) < 0.0003


def test_b3_43_property_zero_in_sample_174():
    import nk.analysis.nagruzka as ng
    h, s = ng.load_population()
    r = s.loc[174]
    assert r.type == 'too_general_large' and r.property_book_value == 0 and r.fixed_assets_value > 2e9


def test_working_pensioner_curve_b3_58_p4():
    """Б3-58 п. 4: кривая работающего получателя пенсии: при 6 млн нагрузка с работодателем 0,134 (у работника 0,345), ступени предельной 0,06 / 0,16 / 0,21."""
    import pandas as pd
    from nk import total
    from nk.analysis import gorizont
    Y = 6e6
    assert round((total.worker(Y / 12)['total'] + gorizont.pensioner_worker_direct(Y / 12)) / Y, 3) == 0.134
    d = pd.read_csv('data/results/v3_krivye.csv')
    g = d[d.kind == 'worker_pensioner']
    assert set(g.marginal.dropna().round(2)) >= {0.06, 0.16, 0.21}
    assert g.marginal.max() < 1
