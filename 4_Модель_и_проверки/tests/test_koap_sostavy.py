from nk.analysis import koap_sostavy as K

ROW = {(r['art'], r['part']): r for r in K.T}


def test_fixed_fine_vs_amount_Н3_8_6():
    assert K.fine(ROW[('287', '1')], 'крупное', 1e8) == 216250
    assert K.fine(ROW[('278', '1')], 'крупное', 1e8) == 8e7
    assert K.fine(ROW[('279', '2')], 'малое', 1e7) == 21625
    assert K.fine(ROW[('279', '1')], 'малое', 1e7) == 2e6


def test_275_5_over_vat_Н3_8_7():
    T0 = 10000 * K.MRP
    fine = 0.15 * T0
    vat = 0.16 * 0.2 * T0
    assert round(fine) == 6487500 and round(vat) == 1384000 and round(fine / vat, 2) == 4.69


def test_class_jump_and_variants():
    a = K.fine(ROW[('278', '1')], 'малое', 1e7), K.fine(ROW[('278', '1')], 'среднее', 1e7)
    assert a == (2e6, 5e6)
    assert K.fine(ROW[('277', '1')], 'среднее', 1e8, 'A') == 3e7 and K.fine(ROW[('277', '1')], 'среднее', 1e8, 'B') == 129750
    assert K.fine(ROW[('278', '1')], 'физлицо', 1000) == 43250


def test_every_article_found_and_table_complete():
    arts = {r['art'] for r in K.T}
    assert len(K.T) == 66 and len(arts) == 19
    assert all(K.art_line(a) > 2600 for a in arts)
    assert len(K.table('A')) == 792


def test_gap_rows_g3_13():
    # Г3-13: ст. 285 ч. 2 банк 50% против ст. 279 ч. 2 агент 5 МРП при 10 000 000 тг
    assert K.fine(ROW[('285', '2')], 'крупное', 1e7) == 5e6
    assert K.fine(ROW[('279', '2')], 'малое', 1e7) == 21625
    assert K.fine(ROW[('279', '2')], 'крупное', 1e7) == 86500
    assert K.fine(ROW[('285', '3')], 'крупное', 0) == 129750 and K.fine(ROW[('285-1', '4')], 'малое', 0) == 129750
    assert K.fine(ROW[('284', '20')], 'крупное', 0) == 648750 and K.fine(ROW[('280-1', '6')], 'среднее', 0) == 432500
    assert K.fine(ROW[('286', '')], 'крупное', 0) == 216250


def test_287_1_variant_b_r3_8_3():
    """Г3-16 п. 2, Р3.8-3: крупное ТОО не уплатило 100 000 000 тг заявленного НДС: А 50 МРП = 216 250 тг, Б 0 (пени по НК ст. 5 в обоих)."""
    assert K.fine(ROW[('287', '1')], 'крупное', 1e8, 'A') == 216250
    assert K.fine(ROW[('287', '1')], 'крупное', 1e8, 'B') == 0
    assert K.fine(ROW[('287', '1')], 'физлицо', 1e8, 'B') == 0


def test_283_1_waybills_g3_16():
    """Г3-16 п. 1: КоАП ст. 283-1 ч. 1-6: крупное 30, 60, 50, 100, 200, 400 МРП; ч. 5, 6 с конфискацией."""
    big = [K.fine(ROW[('283-1', p)], 'крупное', 0) for p in '123456']
    assert big == [x * K.MRP for x in (30, 60, 50, 100, 200, 400)]
    assert K.fine(ROW[('283-1', '1')], 'физлицо', 0) == 5 * K.MRP
