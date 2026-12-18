"""В3-12: развилка variant таблицы составов КоАП (nk/analysis/koap_sostavy.py), ветка B на всей таблице.
Различия A и B только в составах с развилкой: ст. 277 ч. 1, ст. 278 ч. 1 (единицы), ст. 287 ч. 1 (Р3.8-3)."""
from nk.analysis import koap_sostavy as K

DIFF = {('277', '1'), ('278', '1'), ('287', '1')}


def test_table_variant_b_same_shape_and_diff_only_in_variant_rows():
    a, b = K.table('A'), K.table('B')
    assert len(a) == len(b) == 792
    assert list(a.art) == list(b.art) and list(a.cls) == list(b.cls)
    for i in range(len(a)):
        key = (a.art.iloc[i], a.part.iloc[i])
        fa, fb = a.fine.iloc[i], b.fine.iloc[i]
        if key not in DIFF:
            assert fa == fb, key
    assert any(a.fine.iloc[i] != b.fine.iloc[i] for i in range(len(a)))


def test_table_variant_b_287_zero_and_278_in_mrp():
    b = K.table('B')
    r = b[(b.art == '287') & (b.part == '1')]
    assert len(r) > 0 and (r.fine.dropna() == 0).all()
    r = b[(b.art == '278') & (b.part == '1') & (b.cls == 'малое')]
    assert len(r) > 0 and (r.fine == 20 * K.MRP).all()


def test_zerno_refund_speed_scenario_reading_b_differs_from_a():
    """zerno.refund_speed.scenario(reading): ветка B расходится с A и пропорциональна своим возвратам."""
    from nk.applied.zerno.refund_speed import scenario, refund_per_t
    a = scenario(180, 30, 0.16, 'A')
    for rd in ('B',):
        b = scenario(180, 30, 0.16, rd)
        ra, rb = refund_per_t('A'), refund_per_t(rd)
        assert ra != rb
        assert a['возвраты_в_год_тг'] != b['возвраты_в_год_тг']
        assert (a['высвобождено_капитала_тг'] / a['возвраты_в_год_тг']
                == __import__('pytest').approx(b['высвобождено_капитала_тг'] / b['возвраты_в_год_тг']))
