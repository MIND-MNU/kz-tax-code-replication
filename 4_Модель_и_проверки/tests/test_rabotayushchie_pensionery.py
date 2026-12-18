from nk.analysis.rabotayushchie_pensionery import run


def test_sensitivity_working_pensioners_g3_42():
    """Г3-42: 1 540 домохозяйств с работником из 1 839; прямые налоги падают с ростом доли, Какуани растёт, знак индексов не меняется."""
    o, nw, nh = run()
    # было 1 839 домохозяйств, Какуани 0,0186, Суитс 0,0127; после правок ядра (docs/v5/yadro/w_run.md: прочие доходы домохозяйств) и пересборки
    # v3_nagruzka.csv (R1, docs/v5/yadro/r1_peresborka.md) 1 847, 0,0192, 0,0132: числа сняты с данных
    assert (nw, nh) == (1540, 1847)
    assert list(o.n_households) == [0, 77, 154, 308]
    assert o.direct_total.is_monotonic_decreasing
    assert o.kakwani.is_monotonic_increasing and (o.kakwani > 0).all() and (o.suits > 0).all()
    assert round(o.kakwani[0], 4) == 0.0192 and round(o.suits[3], 4) == 0.0132
