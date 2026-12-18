from nk.analysis import povedenie as p


def test_povedenie_scenarios_monotone_and_range():
    d = p.build()
    assert set(d['доля принявших']) == {0.1, 0.3, 0.6}
    d = d[d['набор'] != 'разложение набора 1']       # Г3-11: части могут быть отрицательными (взносы при дроблении, бюджетный НДС)
    for (_, _, _), g in d.groupby(['набор', 'механизм', 'субъектов']):
        v = g.sort_values('доля принявших')['потеря поступлений, млн тг'].tolist()
        assert v == sorted(v) and v[0] > 0
        assert abs(v[2] / v[0] - 6.0) < 1e-6          # линейно по доле принявших


def test_split_components_sum_g3_11():
    sc = p.split_components()
    # было 845 строк, 389 с добровольным НДС, 1058,6 / 452,6 / -324,1 млн; после правок ядра (docs/v5/yadro/w1a_nds_eksport.md: экспорт по нулевой
    # ставке; w1b_platezhi_rabotodatelya.md: платежи работодателя в переборе; w1d_kfh.md: взносы главы КФХ) и пересборки v3_poisk.csv (R1,
    # docs/v5/yadro/r1_peresborka.md) 842 строки, 418, 1346,8 / 644,4 / -194,4 млн
    # I11a п. 16 (НДС в цене закупок в обоих путях, двойной вычет зачёта снят; docs/v5/yadro/i11a.md раздел 16): было 842 строки и 418 с добровольным НДС
    # (его выигрыш был артефактом двойного вычета); стало 868 строк, добровольный НДС лучшим не бывает (0)
    assert len(sc) == 868
    assert (sc.gain - sc.gain_tax - sc.gain_contrib - sc.gain_vat).abs().max() < 1e-3
    v = sc[sc.best.str.contains('добровольный')]
    assert len(v) == 0
    dv = p.dividends_mechanism()
    assert round(dv[dv.gain > 1].gain.sum() * 0.6 / 1e6, 1) == 9.7
