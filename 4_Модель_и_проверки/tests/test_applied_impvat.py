import math
from datetime import date
from nk.applied.impvat.model import run, Params, frozen_stock, SCHEMES

P = Params()


def test_offset_method_has_no_cash_and_no_cost():
    for s in ('equip_3c_offset', 'eaeu_offset'):
        r = run(s, P)
        assert r['уплачено_деньгами'] == 0 and r['цена_денег_тг'] == 0 and r['дни'] == 0


def test_vat_is_16_percent_of_value():
    assert math.isclose(run('raw_3c_domestic', P)['НДС_импорта'], 160_000)


def test_domestic_raw_net_date_is_25th_of_second_month_after_quarter():
    r = run('raw_3c_domestic', P)        # выпуск 10.02.2026: квартал 1, ст. 506 пп. 1): 25 мая
    assert r['дата_возврата_или_нетто'] == date(2026, 5, 25) and r['дни'] == (date(2026, 5, 25) - date(2026, 2, 10)).days


def test_eaeu_credit_not_before_20th_next_month():
    r = run('eaeu_cash', Params(release=date(2026, 3, 25)))      # НДС уплачен 20.04: зачёт в К2, нетто 25.08 (ст. 481 п. 2 пп. 2))
    assert r['дата_уплаты'] == date(2026, 4, 20) and r['дата_возврата_или_нетто'] == date(2026, 8, 25)


def test_export_refund_full_when_constant_and_part_when_not():
    # убыточный экспортёр (выручка 500 000 при затратах 1 000 000): превышение 120 000, при непостоянной реализации возврат только зачёт по нулевому обороту 80 000
    kw = dict(export_share=0.5, markup=-0.5)
    full, part = run('raw_3c_export', Params(constant=True, **kw)), run('raw_3c_export', Params(constant=False, **kw))
    assert math.isclose(full['возврат'], 120_000) and math.isclose(part['возврат'], 80_000) and math.isclose(part['переносится'], 40_000)


def test_simplified_refund_is_earlier():
    a, b = run('raw_3c_export', Params(simplified=True)), run('raw_3c_export', Params(simplified=False))
    assert a['дата_возврата_или_нетто'] < b['дата_возврата_или_нетто'] and a['цена_денег_тг'] < b['цена_денег_тг']


def test_investor_without_sales_not_refunded_cost_grows_with_ramp():
    assert run('equip_3c_cash', Params(ramp_months=24))['цена_денег_тг'] > run('equip_3c_cash', Params(ramp_months=6))['цена_денег_тг']
    assert run('equip_3c_cash', P)['возврат'] is None


def test_no_credit_loses_whole_vat():
    assert run('no_credit', P)['потеря_тг'] == 160_000


def test_frozen_stock_is_littles_law():
    r = run('raw_3c_export', P)
    assert math.isclose(frozen_stock('raw_3c_export', P, 1e9), 1e9 * r['дни'] / 365)
    assert frozen_stock('equip_3c_offset', P, 1e9) == 0 and frozen_stock('no_credit', P, 1e9) == 0


def test_all_schemes_run():
    for s in SCHEMES:
        assert run(s, P)['НДС_импорта'] == 160_000


def test_otrasli_table_orders_schemes():
    from nk.applied.impvat.otrasli import table
    t = {r['отрасль']: r for r in table()}
    assert all(r['безвозвратно_тг'] == 0 for k, r in t.items() if r['схема'] not in ('no_credit', 'reduced_sale'))
    assert t['сельхозтехника: покупатель вне НДС']['безвозвратно_тг'] == 1_000_000_000
    assert t['оборудование из перечня метода зачёта']['заморожено_тг_на_1_млрд_НДС'] == 0
    assert t['стройматериалы: новый завод, оборудование вне перечня метода зачёта (производимое в РК), разовое вложение']['заморожено_тг_на_1_млрд_НДС'] == 1_000_000_000


def test_scale_bounds_import_vat_share_and_ordering():
    from nk.applied.impvat.otrasli import scale_bounds
    b = {r['схема']: r for r in scale_bounds()}
    assert b['equip_3c_offset']['цена_денег_млрд_тг_в_год'] == 0
    assert round(b['eaeu_cash']['доля_ввозного_НДС_в_общем'], 3) == 0.553          # 1 232 из 2 228 млрд тг, ЕЭК
    assert b['eaeu_cash']['цена_денег_млрд_тг_в_год'] < b['raw_3c_domestic']['цена_денег_млрд_тг_в_год'] < b['raw_3c_export']['цена_денег_млрд_тг_в_год']
    assert b['no_credit']['цена_денег_млрд_тг_в_год'] == 2464.0


def test_otrasli_g4_32_rows_follow_norms():
    from nk.applied.impvat.otrasli import table
    t = {r['отрасль']: r for r in table()}
    plant = next(r for k, r in t.items() if k.startswith('стройматериалы: новый завод'))
    assert plant['характер'] == 'разово' and plant['дни'] == 365 and 'ст. 125 п. 2 пп. 3)' in plant['основание']
    offs = next(r for k, r in t.items() if k.startswith('новый завод: оборудование, которого'))
    assert offs['заморожено_тг_на_1_млрд_НДС'] == 0 and 'ст. 508 п. 1' in offs['основание']
    pharma = next(r for k, r in t.items() if 'ГОБМП' in k and 'вариант Б' in k)
    assert pharma['безвозвратно_тг'] == 1_000_000_000 and 'ст. 474 пп. 28)' in pharma['основание']
    asm = [r for k, r in t.items() if 'сборк' in k]
    assert any(r['схема'] == 'exempt_import' and r['безвозвратно_тг'] == 0 for r in asm)
    assert any(r['схема'] == 'no_credit' and 'ст. 474 пп. 29)' in r['основание'] for r in asm)
    nc = next(r for k, r in t.items() if k.startswith('сельхозтехника'))
    assert nc['цена_денег_тг_в_год'] == 0 and 'ст. 99' not in nc['основание'] and 'ст. 447 п. 1' in nc['основание']


# Г4-35 (12.2в): фарма на коммерческом рынке по ст. 503 п. 2 пп. 1) (5% 2026, 10% 2027); ввоз субстанций 16% (вариант Б)
def test_g4_35_pharma_loss_2026_is_593_75_mln_per_bn_import_vat():
    from nk.applied.impvat.model import run, Params
    r = run('reduced_sale', Params(value=6.25e9, vat_import_rate=0.16))      # ввоз 1 млрд тг НДС
    assert r['НДС_импорта'] == 1_000_000_000
    assert math.isclose(r['потеря_тг'], 593_750_000, rel_tol=1e-9)           # 1 - 1,3 x 5/16 = 59,4%


def test_g4_35_pharma_loss_2027_is_18_75_percent():
    from nk.applied.impvat.model import run, Params
    r = run('reduced_sale', Params(value=6.25e9, vat_import_rate=0.16, release=date(2027, 2, 10)))
    assert math.isclose(r['потеря_тг'], 187_500_000, rel_tol=1e-9)           # 1 - 1,3 x 10/16 = 18,75%


def test_g4_35_break_even_markup_220_and_60_percent():
    from nk.applied.impvat.model import run, Params
    # превышение 0 при наценке 220% (2026) и 60% (2027); чуть ниже появляется превышение
    assert run('reduced_sale', Params(value=1e6, vat_import_rate=0.16, markup=2.2))['потеря_тг'] == 0
    assert run('reduced_sale', Params(value=1e6, vat_import_rate=0.16, markup=2.19))['потеря_тг'] > 0
    assert run('reduced_sale', Params(value=1e6, vat_import_rate=0.16, markup=0.6, release=date(2027, 2, 10)))['потеря_тг'] == 0
    assert run('reduced_sale', Params(value=1e6, vat_import_rate=0.16, markup=0.59, release=date(2027, 2, 10)))['потеря_тг'] > 0


def test_g4_35_variant_a_substances_at_5_percent_like_raw():
    from nk.applied.impvat.model import run, Params
    r = run('reduced_sale', Params(vat_import_rate=0.05))
    assert r['дни'] == 104 and r['потеря_тг'] == 0 and r['НДС_импорта'] == 50_000


def test_g4_35_gobmp_variant_a_is_16_percent_sale_with_credit():
    from nk.applied.impvat.otrasli import table
    t = {r['отрасль']: r for r in table()}
    a = next(r for k, r in t.items() if 'ГОБМП' in k and 'вариант А' in k)
    assert a['схема'] == 'raw_3c_domestic' and a['безвозвратно_тг'] == 0 and 'ст. 474 пп. 28)' in a['основание']


def test_g4_35_assembly_row_names_conditions_of_479_p1_pp9():
    from nk.applied.impvat.otrasli import table
    t = {r['отрасль']: r for r in table()}
    row = next(r for k, r in t.items() if 'промышленная сборка по соглашению' in k)
    assert row['схема'] == 'exempt_import'
    assert 'Qyzyljar' in row['отрасль'] and 'ст. 479 п. 1 пп. 9)' in row['основание'] and 'специального инвестиционного контракта' in row['основание']
    assert any('без условий ст. 479 п. 1 пп. 9)' in k and r['схема'] == 'raw_3c_domestic' for k, r in t.items())


def test_g4_45_art134_deferral_shortens_freeze_not_below_zero():
    # НК ст. 134: срок отсрочки в НК не задан (п. 3), 0 по умолчанию; отсрочка сокращает заморозку и упирается в нетто-платёж
    base = run('raw_3c_domestic', P)
    d30 = run('raw_3c_domestic', Params(art134_days=30))
    big = run('raw_3c_domestic', Params(art134_days=10_000))
    assert d30['дни'] == base['дни'] - 30
    assert big['дни'] > 0 and big['цена_денег_тг'] > 0 and big['дни'] < base['дни']   # Г4-54: сдвиг не дальше конца периода зачёта (ст. 480 п. 7 пп. 1))
    e0, e60 = run('raw_3c_export', P), run('raw_3c_export', Params(art134_days=30))
    assert e60['дни'] == e0['дни'] - 30 and e60['цена_денег_тг'] < e0['цена_денег_тг']
    assert run('raw_3c_domestic', Params(art134_days=0)) == base
