from nk.analysis import kfh_porog as K


def test_kfh_porog_counts():
    """Б3-72: НДС с дополнительным зачётом НК ст. 490 п. 4 (к уплате 20% начисленного при закупках без НДС)."""
    # было K.run() без экспорта; по норме экспорт КФХ на общем порядке облагается по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4; задание I7, умолчание
    # nk.vat_pop.VAT_EXPORT='confirmed'): числа ниже относятся к варианту 'unconfirmed' (ст. 503 п. 4 ч. 2, весь оборот по 16 %)
    d = K.run(vat_export='unconfirmed')
    for ball, up, down, s in ((30, 3, 20, -55_394_755), (50, 4, 19, -38_748_505), (70, 6, 17, -13_782_005)):
        g = d[(d.farm_land_ha == 5000) & (d.ball == ball)]
        assert len(g) == 23 and int((g.delta > 0).sum()) == up and int((g.delta < 0).sum()) == down and abs(g.delta.sum() - s) < 2
    for ball, up, s in ((30, 0, -70_907_799), (50, 0, -67_578_549), (70, 1, -62_585_249)):
        g = d[(d.farm_land_ha == 1000) & (d.ball == ball)]
        assert int((g.delta > 0).sum()) == up and abs(g.delta.sum() - s) < 2
    g = d[(d.farm_land_ha == 5000) & (d.ball == 50)]
    # было: vat_accrued = 16% (прибыль + ФОТ) = 124 247 868,96 и vat = 20% vat_accrued; по норме НДСобл начисляется с оборота
    # (НК ст. 490 п. 4, sources/nk/st_0490.txt:42), а 16% закупок идут в НДСрз (vat_credit); к уплате 20% (НДСобл - НДСрз), сумма та же (доля закупок с НДС 1.0)
    reg = g[g.turnover > K.VAT_THRESHOLD]
    assert abs(g.vat.sum() - 24_849_573.8) < 1 and abs(g.vat_accrued.sum() - 0.16 * reg.turnover.sum()) < 1
    assert abs((g.vat_accrued - g.vat_credit).sum() - 124_247_868.96) < 1
    assert abs(g.vat.sum() - 0.2 * (g.vat_accrued - g.vat_credit).sum()) < 1
