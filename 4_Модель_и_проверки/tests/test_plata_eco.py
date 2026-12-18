

def test_coefficient_other_ash_rows_zh2_30():
    """Ж2-30: НК ст. 640 п. 3 пп. 1), п. 4 пп. 1), п. 5 пп. 1), 2), п. 6 пп. 1), 2): «иные плательщики», строки 1.2.4 и 1.2.1 таблиц п. 10, 11."""
    from nk.fees import plata_eco as P
    assert P.coefficient(2026, 1, True, 'other', 'p10', '1.2.4') == 2
    assert P.coefficient(2026, 1, True, 'other', 'p10', '1.2.1') == 2
    assert P.coefficient(2029, 1, True, 'other', 'p11_1', '1.2.4') == 4
    assert P.coefficient(2032, 1, True, 'other', 'p11_2', '1.2.4') == 8
    assert P.coefficient(2035, 1, True, 'other', 'p11_2', '1.2.4') == 8
    assert P.coefficient(2032, 1, False, 'other', 'p11_2', '1.2.4') == 2
    assert P.coefficient(2035, 1, False, 'other', 'p11_2', '1.2.4') == 4
    assert P.coefficient(2026, 1, True, 'other', 'p10', '1.2.4', table_reading='B') == 2
    assert P.coefficient(2026, 1, True, 'monopoly', 'p12', '1.2.4') == 0.1
    assert P.coefficient(2026, 1, True, 'monopoly', 'p10', '1.2.4', table_reading='B') == 1.0
    # пример: 100 000 т золошлаков 0,66 МРП, 4 325: 570 900 000
    assert round(100_000 * 0.66 * 4325 * P.coefficient(2026, 1, True, 'other', 'p10', '1.2.4'), 2) == 570_900_000
