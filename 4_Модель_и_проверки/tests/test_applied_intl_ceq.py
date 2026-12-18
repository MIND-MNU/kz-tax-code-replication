import numpy as np
from nk.applied.intl import ceq
from nk.analysis.raspredelenie import gini


def test_concepts_order_and_identity():
    h, d, p = ceq.load()
    c = ceq.concepts(h, d, p)
    assert (c.disposable <= c.pre + 1e-9).all() and (c.consumable <= c.disposable + 1e-9).all()
    tax = h[d].sum(axis=1) / h['size']
    pen = h[p].sum(axis=1) / h['size']
    # В4-3 п. 1: CEQ рис. 1-1, дофискальный доход = рыночный минус взносы на пенсию (отложенный доход); располагаемый = дофискальный минус прямые налоги
    assert np.allclose(c.market - c.pre, pen)
    assert np.allclose(c.pre - c.disposable, tax)
    t = ceq.concepts(h, d, p, 'transfer')
    assert np.allclose(t.pre, t.market) and np.allclose(t.market - t.disposable, tax + pen)


def test_gini_and_kakwani_sign():
    h, d, p = ceq.load()
    kt, g = ceq.kakwani_table(h, d, p)
    by = {r[0]: r for r in kt}
    c = ceq.concepts(h, d, p)
    assert abs(g - ceq.wgini(c.pre, c['size'])) < 1e-12
    assert by['tax:ИПН'][3] > 0.05                       # ИПН прогрессивный
    assert by['vat_consumption (допущение 11.7)'][3] < 0  # НДС потребления регрессивный
    assert by['tax:ВОСМС за себя'][3] < 0                  # фиксированный взнос самозанятых регрессивный
    gt = ceq.gini_table(h, d, p)
    assert all(r[2] >= r[3] >= r[4] - 1e-3 for r in gt)


def test_deciles_shape():
    h, d, p = ceq.load()
    t = ceq.decile_table(h, d, p)
    # было 1 839 домохозяйств с доходом, 5 730 человек; после правок ядра (docs/v5/yadro/w_run.md: прочие доходы домохозяйств, 384 члена) и
    # пересборки v3_nagruzka.csv (R1, docs/v5/yadro/r1_peresborka.md) 1 847 и 5 746: числа сняты с данных
    assert len(t) == 10 and abs(t['доля дофискального дохода %'].sum() - 100) < 0.05 and t.persons.sum() == 5746


def test_b4_3_weighted_gini_matches_replication():
    # воспроизведение аудитора 3 относится к набору без имущественных налогов (include_property=False)
    """В4-3: значения аудитора 3 по CEQ: по домохозяйствам 0,4104 / 0,4043 / 0,4042; по людям рыночный 0,3997, CEQ-сценарий 0,3978 -> 0,3921."""
    h, d, p = ceq.load(include_property=False)
    gt = {(r[0].split()[1], r[1][:4]): r for r in ceq.gini_table(h, d, p)}
    cd = ceq.concepts(h, d, p)
    # было (воспроизведение аудитора 3 на прежних данных): 1 839 домохозяйств, 5 730 человек; Джини 0,4104 / 0,4043 / 0,4042; по людям
    # 0,3978 / 0,3921, рыночный 0,3997; Какуани ИПН 0,114. После правок ядра (docs/v5/yadro/w_run.md: прочие доходы домохозяйств) и пересборки
    # v3_nagruzka.csv (R1, docs/v5/yadro/r1_peresborka.md) стало (снято с данных):
    assert len(h) == 1847 and int(h['size'].sum()) == 5746
    assert [round(ceq.gini(x), 4) for x in (cd.pre, cd.disposable, cd.consumable)] == [0.4112, 0.405, 0.4048]
    assert [round(ceq.wgini(x, cd['size']), 4) for x in (cd.pre, cd.disposable)] == [0.398, 0.3922]
    assert round(ceq.wgini(cd.market, cd['size']), 4) == 0.4
    kt, g = ceq.kakwani_table(h, d, p)
    by = {r[0]: r for r in kt}
    assert round(by['tax:ИПН'][5], 3) == 0.115   # без весов, как у аудитора (было 0,114)


def test_t11b_imushchestvennye_nalogi_v_t9():
    # 12.T11б-2 (Н3.2-11): налоги на имущество физлиц, землю при жилье и транспорт входят в прямые налоги T9
    h, d, p = ceq.load()
    assert set(['w2:Имущество физлица', 'w2:Земля при жилье', 'w2:Транспорт физлица']) <= set(d)
    h0, d0, _ = ceq.load(include_property=False)
    assert len(d) == len(d0) + 3
    cd, cd0 = ceq.concepts(h, d, p), ceq.concepts(h0, d0, p)
    # налоги на имущество снижают располагаемый доход, рыночный не меняется
    assert (cd.disposable <= cd0.disposable + 1e-9).all()
    assert abs(cd.pre.sum() - cd0.pre.sum()) < 1e-6


def test_b4_3_weighted_formulas_equal_unweighted_with_equal_weights():
    import numpy as np
    from nk.analysis.raspredelenie import concentration
    rng = np.random.default_rng(1)
    x = rng.lognormal(0, 1, 200); v = x * rng.uniform(0.5, 1.5, 200)
    w = np.ones(200)
    assert abs(ceq.wgini(x, w) - gini(x)) < 1e-9
    assert abs(ceq.wconc(x, v, w) - concentration(x, v)) < 1e-9
    # вес-повтор: человек = строка, повторённая size раз
    w2 = rng.integers(1, 5, 200).astype(float)
    xr = np.repeat(x, w2.astype(int))
    assert abs(ceq.wgini(x, w2) - gini(xr)) < 0.01
    dec = ceq.wdecile(x, w2)
    assert set(dec) == set(range(10))


def test_b4_4_kakwani_sign_threshold_same_in_csv():
    """В4-4 п. 3: порог |К| < 0,005 «пропорциональный» одинаково в таблице и функции."""
    assert ceq.kakwani_sign(0.0001) == 'пропорциональный' and ceq.kakwani_sign(-0.0049) == 'пропорциональный'
    assert ceq.kakwani_sign(0.0051) == 'прогрессивный' and ceq.kakwani_sign(-0.0051) == 'регрессивный'
    h, d, p = ceq.load()
    kt, g = ceq.kakwani_table(h, d, p)
    for r in kt:
        assert r[4] == ceq.kakwani_sign(r[3])


def test_wgini_reproduces_ceq_handbook_tables_2_9_and_2_10():
    """В4-5 п. 1: CEQ Handbook 2022 Vol. 1, гл. 2, табл. 2-9 и 2-10 (vendor/v4/НЕ_ДЛЯ_ОПУБЛИКОВАНИЯ_ceq_handbook_2022_vol1.txt, стр. 200-201): Джини при равных весах."""
    w = np.ones(4)
    inc = np.array([10., 20., 30., 40.])
    cases = [
        ([10., 20., 30., 40.], 0.2500),
        ([1., 10., 28., 40.], 0.4272), ([10.3, 23.5, 37., 50.2], 0.2752), ([1.3, 13.5, 35., 50.2], 0.4205),   # табл. 2-9
        ([10., 18.45, 26.9, 35.35], 0.2329), ([11., 21.8, 32.8, 43.7], 0.2495), ([11., 20.25, 29.7, 39.05], 0.2340),  # табл. 2-10
    ]
    for x, g in cases:
        assert abs(ceq.wgini(np.array(x), w) - g) < 5e-5, (x, g)
