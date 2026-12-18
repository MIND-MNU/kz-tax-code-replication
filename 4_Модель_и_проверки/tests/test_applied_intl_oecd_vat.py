from nk.applied.intl import oecd_vat as o
from nk.applied.impvat.model import run, Params


def test_offset_methods_neutral():
    r = {x['схема']: x for x in o.schemes_burden()}
    for s in ('equip_3c_offset', 'eaeu_offset'):
        assert r[s]['невозвратно_тг'] == 0 and r[s]['цена_денег_тг'] == 0


def test_no_credit_whole_vat_stays():
    r = {x['схема']: x for x in o.schemes_burden()}
    assert r['no_credit']['невозвратно_доля'] == 1.0


def test_import_export_cost_is_known_figure():
    r = {x['схема']: x for x in o.schemes_burden()}
    assert round(r['raw_3c_export']['цена_денег_тг']) == 11993          # Н4.2-1: 7,5% суммы НДС


def test_zerno_non_payer_farm_leaves_vat_with_exporter():
    z = [x for x in o.zerno_burden() if x['режим_хозяйства'] == 'oyr_no_vat' and x['сделка'].startswith('1')][0]
    assert z['доля'] == 1.0


def test_population_covers_all_subjects():
    ps = o.population_stuck()
    assert sum(g['n'] for g in ps.values()) == 1000
    assert ps['плательщики']['остаётся_тг'] == 0.0
    assert ps['спецрежимы_и_самозанятые']['остаётся_тг'] > 0


def test_threshold_pair_two_indicators_not_summed():
    t = o.threshold_pair()
    assert abs(t['ниже']['оборот'] - 43_250_000) < 2 and abs(t['выше']['оборот'] - 43_250_000) < 2
    # бремя на бизнесе (2.1): у не плательщика 0,16 x закупок, у плательщика 0; знак не зависит от доли закупок
    assert t['ниже']['бремя_бизнеса_невозвратный_входной'] > 0 and t['выше']['бремя_бизнеса_невозвратный_входной'] == 0
    assert t['разница_бремени_бизнеса_тг'] < 0
    # налог в цене для потребителя: 0,16 x закупок против 0,16 x оборот; разница 0,16 x добавленная стоимость > 0
    assert abs(t['ниже']['налог_в_цене_потребителя'] - 4_982_400) < 1
    assert abs(t['выше']['налог_в_цене_потребителя'] - 6_920_000) < 1
    assert t['разница_налога_в_цене_тг'] > 0
    t2 = o.threshold_pair(wage_share=0.5, profit_share=0.3)
    assert t2['разница_бремени_бизнеса_тг'] < 0 and t2['разница_налога_в_цене_тг'] > 0


def test_eaeu_cheaper_than_domestic_export():
    d = {x['канал']: x for x in o.import_vs_domestic()}
    assert d['eaeu_cash']['против_внутренней_закупки_тг'] < 0


def test_ra_gap_adb_tables_consistent():
    from nk.applied.intl import ra_gap as r
    for x in r.adb_check():
        assert x['разрыв_пересчёт'] == x['разрыв_в_таблице']
        assert x['tvr_пересчёт'] == x['tvr_в_таблице']
        assert x['сумма_использований'] == x['теор']


def test_ra_gap_reverse_identity():
    from nk.applied.intl import ra_gap as r
    assert abs(r.compliance_gap(0.5, 0.2) - 0.375) < 1e-12
    assert r.compliance_gap(0.4, 0.0) == 0.6


def test_lgoty_474_all_48_subitems_in_code():
    from nk.applied.intl import ra_gap as r
    L = r.lgoty_474()
    assert len(L) == 48 and all(x['в_коде'] for x in L)
