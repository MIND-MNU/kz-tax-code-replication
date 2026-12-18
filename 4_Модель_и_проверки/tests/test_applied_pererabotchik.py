from nk.applied.pererabotchik.model import Proc, run, annual, thematic_share


def test_domestic_has_no_refund_and_pays_net():
    r = run('third', Proc(export_share=0.0))
    assert r['вид'] == 'нетто-платёж' and r['возврат'] == 0 and r['НДС'] == 160_000


def test_full_export_refunds_everything_in_thematic_order():
    r = run('third', Proc(export_share=1.0))
    assert r['вид'] == 'возврат' and abs(r['возврат'] - 160_000) < 1e-6 and r['переносится'] == 0
    # выпуск 10.02.2026, декларация 15.05.2026, 55 рабочих дней с праздниками (nk.core.calendar), как 12.1.1д: возврат 03.08.2026 (без праздников было бы 31.07)
    assert r['дни'] == 174 and str(r['дата_возврата_или_нетто']) == '2026-08-03'


def test_simplified_needs_confirmed_refund_in_last_12_months():
    # НК ст. 127 п. 3 пп. 2): у начинающего экспортёра упрощённого порядка нет, даже если хочет и экспорт 100%
    new = annual('third', Proc(export_share=1.0, simplified=True, confirmed_12m=False))
    old = annual('third', Proc(export_share=1.0, simplified=True, confirmed_12m=True))
    assert new['цена_денег_год_тг'] == 15_023_342 and old['цена_денег_год_тг'] == 9_973_479  # было 14 981 260 и 9 847 233: срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)


def test_export_costs_more_than_domestic_sale():
    d = annual('third', Proc(export_share=0.0))['цена_денег_год_тг']
    e = annual('third', Proc(export_share=1.0))['цена_денег_год_тг']
    assert (d, e) == (8_963_507, 15_023_342) and e - d == 6_059_835  # было 14 981 260, разница 6 017 753: срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)
    # было 14 181 699: срок НДС при импорте из ЕАЭС (ст. 530 п. 5) без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (пачка p06, vat_docs._day20_next_month)
    assert annual('eaeu', Proc(export_share=1.0))['цена_денег_год_тг'] == 14_153_644  # было 14 132 603: срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)


def test_steady_state_simplified_needs_thematic_check_every_12_months():
    # Г4-30 п. 1: упрощённый возврат идёт «без налоговой проверки» (ст. 127 п. 1), подтверждает только тематическая проверка (п. 3 пп. 2)):
    # при квартальных требованиях тематической идёт примерно каждое пятое (по датам 3 из 14), поэтому цена выше, чем при подтверждении на весь год
    assert abs(thematic_share() - 3 / 14) < 1e-9
    st = annual('third', Proc(export_share=1.0, simplified=True, steady=True))['цена_денег_год_тг']
    full = annual('third', Proc(export_share=1.0, simplified=True, confirmed_12m=True))['цена_денег_год_тг']
    them = annual('third', Proc(export_share=1.0))['цена_денег_год_тг']
    assert (st, full, them) == (11_055_593, 9_973_479, 15_023_342) and full < st < them and st - full == 1_082_114  # было 10 947 382, 9 847 233, 14 981 260, разница 1 100 149: срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)


def test_average_term_weighted_by_amounts_at_half_export():
    # Г4-30 п. 2: возврата ждёт 56 из 160 тыс. тг на партию (35%), остальное гасится нетто-платежом (65%)
    a = annual('third', Proc(export_share=0.5))
    assert (a['средний_срок_дней'], a['замороженный_остаток_тг']) == (131.7, 69_277_808)  # было 131.5 и 69 185 753; срок при полном экспорте 178.0: срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)
    assert abs(0.35 * 178.5 + 0.65 * 106.5 - a['средний_срок_дней']) < 0.1  # смесь по суммам, а не срок всей суммы


def test_constant_flag_follows_share_of_zero_rate_turnover():
    # НК ст. 126 п. 2 пп. 2): постоянная реализация при доле нулевого оборота не менее 70%
    r50 = run('third', Proc(export_share=0.5))
    r70 = run('third', Proc(export_share=0.7))
    assert r50['возврат'] == r50['превышение'] and r70['возврат'] == r70['превышение']  # превышение меньше зачёта по нулевому обороту: на сумму не влияет


def test_processing_procedure_no_import_vat_variant_a():
    # Р4.5-1 вариант А: НК ст. 479 п. 1 пп. 5): импорт под процедуру, освобождающую от налогов, без НДС; ТК ЕАЭС в sources нет (допущение)
    r = run('third', Proc(export_share=1.0, processing=True))
    assert r['НДС'] == 0 and r['возврат'] == 0 and r['цена_денег_тг'] == 0 and r['дни'] == 0
    a = annual('third', Proc(export_share=1.0, processing=True))
    assert a == {'средний_срок_дней': 0.0, 'цена_денег_год_тг': 0, 'замороженный_остаток_тг': 0}


def test_processing_variant_b_unchanged_and_partial_export_refused():
    # вариант Б (по умолчанию) остаётся прежним; частичная переработка не смоделирована
    assert annual('third', Proc(export_share=1.0))['цена_денег_год_тг'] == 15_023_342  # было 14 981 260: срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)
    import pytest
    with pytest.raises(ValueError):
        run('third', Proc(export_share=0.5, processing=True))


def test_processing_not_applicable_to_eaeu_goods():
    # Г4-42: товары из ЕАЭС во взаимной торговле не декларируются, под процедуру переработки не помещаются (НК ст. 479 п. 1 пп. 5))
    import pytest
    with pytest.raises(ValueError):
        run('eaeu', Proc(export_share=1.0, processing=True))
    with pytest.raises(ValueError):
        annual('eaeu', Proc(export_share=1.0, processing=True))
    import csv
    rows = list(csv.DictReader(open('docs/v4/pererabotchik/shemy.csv', encoding='utf-8')))
    assert [r['источник'] for r in rows if 'переработка' in r['порядок возврата']] == ['third']
