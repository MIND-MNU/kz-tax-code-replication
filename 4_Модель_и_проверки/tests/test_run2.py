import pandas as pd
from nk import run2
from nk.population.generator import households, subjects


def test_run2_consistency(tmp_path):
    hh, ss, sh, sj = run2.run2(tmp_path)
    # первая волна не изменилась: суммы совпадают с прогоном первой волны
    s1 = pd.read_csv(run2.ROOT / 'data/results/subjects_burden.csv')
    assert abs(ss.w1_total.sum() - s1.total.sum()) < 1
    assert len(hh) == len(households()) and len(ss) == len(subjects())
    assert (hh.total_all >= hh.w1_total - 1e-6).all() and (ss.total_all >= ss.w1_total - 1e-6).all()
    assert (ss[ss.type == 'self_employed'].w2_total == 0).all()
    assert (tmp_path / 'summary_subjects_all.csv').exists()


def test_wave2_examples():
    class R:  # домохозяйство: легковой 1200 куб. см, жильё 25 млн, участок 0,1 га, без иностранных покупок
        car1_engine_cc, car1_age_years, car2_engine_cc, car2_age_years = 1200, 3, 0, 0
        dwelling_value, second_property_value, land_area_ha, foreign_eshop_purchases_year = 25_000_000, 0, 0.1, 0
    t = run2.hh_wave2(R)
    assert t['Транспорт физлица'] == 2 * 4325 and t['Имущество физлица'] == 46_600 + 0.005 * 5_000_000 - 0 + 0 and round(t['Земля при жилье'], 2) == 1000 * 0.2 + 0.0


def test_a2_56_farm_property_exempt():
    """НК ст. 588 п. 3 пп. 1), ст. 731 п. 1 пп. 3): КФХ на режиме для КФХ: налог на имущество 0 (допущение: имущество производственное)."""
    import pandas as pd
    from nk.run2 import subj_wave2
    row = pd.Series({'type': 'farm', 'vehicles_count': 0, 'property_book_value': 100_000_000, 'payments_to_nonresidents': 0, 'eaeu_import_purchases': 0, 'vat_registered': False})
    assert 'Имущество организации' not in subj_wave2(row)
    row['type'] = 'ip_general'
    assert subj_wave2(row)['Имущество организации'] == 500_000


def test_eaeu_import_vat_for_payer_and_se_fork():
    """Ж3-3 (НК ст. 512 пп. 2)): плательщик НДС платит ввозной НДС ЕАЭС (зачёт идёт отдельно); Р3.4-2 (Ж3-7): самозанятый по варианту А платит, по Б нет."""
    import pandas as pd
    from nk.run2 import subj_wave2
    base = dict(type='ip_general', vehicles_count=0, property_book_value=0, payments_to_nonresidents=0, eaeu_import_purchases=10_000_000, vat_registered=True)
    assert subj_wave2(pd.Series(base))['НДС импорт ЕАЭС'] == 1_600_000
    se = pd.Series({**base, 'type': 'self_employed', 'vat_registered': False})
    assert subj_wave2(se) == {} and subj_wave2(se, se_eaeu_payer=True)['НДС импорт ЕАЭС'] == 1_600_000


def test_housing_base_st600():
    # Е3-12: НК ст. 600 п. 1: стоимость С = Сб x S x К, а не рыночная; при площади 60 кв. м и Сб 60 000 С = 3 600 000
    from collections import namedtuple
    from nk.property.individual import statutory_value, settlement_row, progressive_tax
    Row = namedtuple('Row', 'hh_id dwelling_value dwelling_area_m2 second_property_value')
    assert statutory_value(60.0, 1, k_mrp_=1.0) == 3_600_000
    assert statutory_value(60.0, 24, k_mrp_=1.0) == 162_000
    assert statutory_value(60.0, 1) == round(3_600_000 * 4325 / 3932, 2)     # Б3-8: К изм.мрп 2026 по ст. 600 п. 7
    r = Row(5, 25_000_000, 60.0, 0.0)
    objs = run2.housing_objects(r)
    assert len(objs) == 1 and objs[0] == statutory_value(60.0, settlement_row(5))
    assert run2.housing_objects(r, 'market') == [25_000_000]
    assert run2.housing_objects(Row(5, 25_000_000, 0.0, 0.0)) == [25_000_000]     # площади нет: заданная стоимость
    rows = {settlement_row(i) for i in range(2000)}
    assert rows == {1, 2, 3, 4, 21, 22, 23, 24}
    assert progressive_tax(objs[0]) < progressive_tax(25_000_000)


def test_parent_and_lonely_pensioner_g343():
    """Г3-43: hh 847 при OTHER_READING='parent': земля по пп. 4), имущество с вычетом 1000 МРП по пп. 5) ст. 597 п. 2; ранее 3 015,2 тг вместо 45,1."""
    from nk import total
    from nk.run2 import hh_wave2, lonely_pensioner_hh_ids
    from nk.population.generator import households
    h = households()
    lp = lonely_pensioner_hh_ids(h)
    row = next(r for r in h.itertuples() if r.hh_id == 847)
    assert 847 in lp
    old = total.OTHER_READING
    try:
        total.OTHER_READING = 'parent'
        t = hh_wave2(row, True)
        assert round(t.get('Имущество физлица', 0.0), 1) == 45.1
        assert 'Земля при жилье' not in t
    finally:
        total.OTHER_READING = old
