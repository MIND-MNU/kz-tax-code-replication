import math
from nk.applied.zerno.transport import ROUTES, Route, min_subsidy_tg, evaluate, KZT_PER_USD


def r0(**kw):
    d = dict(name="т", elevator_usd=190, freight_usd=60, competitor_cif=240, base_t=1e6, capacity_t=2e6, subsidised=True)
    d.update(kw)
    return Route(**d)


def test_min_subsidy_is_gap_in_tenge():
    assert math.isclose(min_subsidy_tg(r0()), 10 * KZT_PER_USD)      # 250 - 240 = 10 долл. = 5000 тг


def test_no_subsidy_when_cheaper_than_competitor():
    assert min_subsidy_tg(r0(competitor_cif=300)) == 0


def test_cost_is_rate_times_all_tonnes_and_cost_per_extra():
    e = evaluate(r0(), 25000)
    assert math.isclose(e["затраты_бюджета_тг"], 25000 * (1e6 + e["доп_т"]))
    assert math.isclose(e["тг_на_доп_тонну"], e["затраты_бюджета_тг"] / e["доп_т"])
    assert e["доп_т"] > 0 and 0 < e["доля_на_существующие"] < 1


def test_capacity_caps_extra_tonnes():
    e = evaluate(r0(capacity_t=1.01e6), 30000)
    assert math.isclose(e["доп_т"], 0.01e6)


def test_incremental_only_pays_for_extra_only_and_costs_less():
    a, b = evaluate(r0(), 25000), evaluate(r0(), 25000, incremental_only=True)
    assert math.isclose(b["затраты_бюджета_тг"], 25000 * b["доп_т"]) and b["затраты_бюджета_тг"] < a["затраты_бюджета_тг"]
    assert math.isclose(b["тг_на_доп_тонну"], 25000)


def test_routes_consistent():
    for r in ROUTES:
        assert r.base_t <= r.capacity_t and r.kz_landed > r.elevator_usd


from nk.applied.zerno.route import Measures, route_effect, SHARES, input_vat_per_tonne, COST_OF_MONEY


def test_shares_sum_to_one():
    assert math.isclose(sum(SHARES.values()), 1.0)


def test_input_vat_16_percent_via_core():
    assert math.isclose(input_vat_per_tonne(100000, True), 16000) and input_vat_per_tonne(100000, False) == 0


def test_refund_speedup_financing_formula():
    e = route_effect(r0(), Measures(90, 30))
    assert math.isclose(e["фин_экономия_тг_т"], 16000 * COST_OF_MONEY * 60 / 365)


def test_no_double_counting_pool_split_equals_sum_of_measures():
    m = Measures(90, 30, 25000, 5000)
    e = route_effect(r0(), m)
    parts = route_effect(r0(), Measures(90, 30))["пул_тг_т"] + 25000 + 5000
    assert math.isclose(e["пул_тг_т"], parts)
    assert math.isclose(sum(v for k, v in e.items() if k.startswith("тг_т_")), e["пул_тг_т"])


def test_extra_from_total_cut_not_sum_of_separate_extras():
    a = route_effect(r0(), Measures(90, 90, 25000, 0))["доп_т"]
    b = route_effect(r0(), Measures(90, 30, 0, 0))["доп_т"]
    ab = route_effect(r0(), Measures(90, 30, 25000, 0))["доп_т"]
    assert math.isclose(ab, a + b)        # линейно при одной эластичности: сложение пулов, а не повторный счёт


def test_vat_chain_trader_gets_only_20_percent_of_vat_in_price():
    from nk.applied.zerno.vat_chain import Chain, deal2_via_trader, deal2_transfers
    r = deal2_via_trader('oyr_vat')
    assert math.isclose(r['НДС_в_цене_закупки'], 16000)
    assert math.isclose(r['к_возврату'], 3200) and math.isclose(r['остаётся_затратой_экспортёра'], 12800)
    t = deal2_transfers()
    assert abs(t['сумма']) < 1e-6 and t['трейдер'] < 0 < t['хозяйство']


def test_vat_chain_nonpayer_farm_gets_no_refund_and_own_export_full():
    from nk.applied.zerno.vat_chain import deal1_farm_exports, deal2_via_trader
    assert deal1_farm_exports('kfh_spec')['к_возврату'] == 0 and deal1_farm_exports('simplified')['к_возврату'] == 0
    own = deal1_farm_exports('oyr_vat')
    assert math.isclose(own['к_возврату'], own['входной_НДС_экспортёра']) and own['доп_зачёт_хозяйства_490'] == 0
    assert deal2_via_trader('kfh_spec')['к_возврату'] == 0


def test_vat_chain_processor_reading_switch():
    from nk.applied.zerno.vat_chain import Chain, deal3_processor
    a = deal3_processor('oyr_vat', Chain(reading_484_processor='A'))
    b = deal3_processor('oyr_vat', Chain(reading_484_processor='B'))
    assert b['остаётся_затратой_экспортёра'] == 0 and a['к_возврату'] < b['к_возврату']
    assert math.isclose(a['остаётся_затратой_экспортёра'], 0.8 * a['НДС_в_цене_закупки'])


def test_refund_speed_scales_with_days_and_rate():
    from nk.applied.zerno.refund_speed import scenario
    a = scenario(180, 30, 0.16)
    b = scenario(180, 60, 0.16)
    c = scenario(180, 30, 0.32)
    assert a['высвобождено_капитала_тг'] > b['высвобождено_капитала_тг'] > 0
    assert math.isclose(c['экономия_тг_т_среднее'], 2 * a['экономия_тг_т_среднее'])
    assert scenario(30, 30, 0.16)['высвобождено_капитала_тг'] == 0


def test_refund_speed_trader_per_tonne_formula():
    from nk.applied.zerno.refund_speed import scenario, PAYER_SHARE
    s = scenario(180, 30, 0.16)
    assert math.isclose(s['экономия_тг_т_по_сделкам']['2'], 3200 * PAYER_SHARE * 0.16 * 150 / 365)


def test_tadat_legal_refund_days():
    from nk.applied.intl.tadat import legal_days_from_claim, meets_benchmark
    assert legal_days_from_claim('simplified') == 21 and meets_benchmark('simplified')
    assert legal_days_from_claim('thematic') == 80 and not meets_benchmark('thematic')


from nk.applied.zerno import scenarios as sc
from nk.applied.zerno.route import KPN_RECIPIENT


def test_kpn_rates_from_core():
    assert KPN_RECIPIENT["exporter_profit"] == 0.20 and KPN_RECIPIENT["farm_agri"] == 0.03 and KPN_RECIPIENT["exporter_loss"] == 0.0


def test_kpn_on_subsidy_net_budget_and_pool():
    """А4-16 п. 2: 23 056 тг/т при КПН 20% -> 18 444,8; бюджет нетто = брутто x (1 - 0,2)."""
    m = Measures(90, 90, 23056.0, 0)
    e = route_effect(r0(), m, kpn_recipient="exporter_profit")
    assert math.isclose(e["пул_тг_т"], 23056 * 0.8)
    assert math.isclose(e["затраты_бюджета_нетто_тг"], e["затраты_бюджета_субсидия_тг"] * 0.8)
    assert math.isclose(e["кпн_с_субсидии_тг"], e["затраты_бюджета_субсидия_тг"] * 0.2)
    e0 = route_effect(r0(), m, kpn_recipient="exporter_loss")
    assert e0["затраты_бюджета_нетто_тг"] == e0["затраты_бюджета_субсидия_тг"] and e0["доп_т"] > e["доп_т"]


def test_extra_only_pays_only_extra_tonnes():
    r = r0()
    full = route_effect(r, Measures(90, 90, 25000, 0))
    ex = route_effect(r, Measures(90, 90, 25000, 0, subsidy_extra_only=True))
    assert math.isclose(ex["доп_т"], full["доп_т"]) and math.isclose(ex["затраты_бюджета_субсидия_тг"], 25000 * ex["доп_т"])
    assert ex["переток_на_существующие_тонны_тг"] == 0 and full["переток_на_существующие_тонны_тг"] > 0


def test_transfer_split_sums_to_pool_times_all_tonnes():
    r = r0()
    e = route_effect(r, Measures(90, 30, 25000, 5000))
    assert math.isclose(e["переток_на_существующие_тонны_тг"] + e["переток_на_доп_тонны_тг"], e["пул_тг_т"] * (r.base_t + e["доп_т"]))


def test_scenarios_no_double_counting_between_combos():
    rows = {(x["маршрут"], x["меры"]): x for x in sc.run()}
    for r in ROUTES:
        a, b, ab = rows[(r.name, "A")], rows[(r.name, "D")], rows[(r.name, "AD")]
        if not any(x["упёрлось_в_предел"] for x in (a, b, ab)):
            assert math.isclose(ab["пул_тг_т"], a["пул_тг_т"] + b["пул_тг_т"])
            assert math.isclose(ab["доп_т"], a["доп_т"] + b["доп_т"])


def test_subsidy_extension_zero_on_programme_routes_and_cut_saves_money():
    rows = {(x["маршрут"], x["меры"]): x for x in sc.run()}
    for r in ROUTES:
        assert (rows[(r.name, "B")]["затраты_бюджета_субсидия_тг"] > 0) == (not r.subsidised)
    assert all(x["экономия_бюджета_тг"] > 0 and x["потеряно_т"] >= 0 for x in sc.cut_to_min_rows(pass_through=1.0))   # вся ставка в цену
    # доля мер A-D (0,2): экономия есть только там, где действующая ставка выше минимальной (Г4-26)
    assert all((x["экономия_бюджета_тг"] > 0) == (x["ставка_действующая_тг_т"] > x["ставка_мин_тг_т"]) for x in sc.cut_to_min_rows())


def test_refund_amount_from_vat_chain_core():
    from nk.applied.zerno.refund_speed import refund_per_t, SPLIT, PAYER_SHARE
    r = refund_per_t('A')
    assert math.isclose(sc.avg_refund_per_t('A'), PAYER_SHARE * sum(r[k] * SPLIT[k] for k in r))


def test_measure_d_matches_vat_chain_12800():
    from nk.applied.zerno.refund_speed import SPLIT, PAYER_SHARE
    assert math.isclose(sc.vat80_gain_per_t(), PAYER_SHARE * SPLIT['2'] * 12800)
    rows = {(x["маршрут"], x["меры"]): x for x in sc.run()}
    r = ROUTES[0]
    assert math.isclose(rows[(r.name, "D")]["затраты_бюджета_ндс_тг"], sc.vat80_gain_per_t() * (r.base_t + rows[(r.name, "D")]["доп_т"]))


def test_refund_conditions_g4_23():
    """НК ст. 125 п. 3: заготорганизация АПК и период с дополнительным зачётом ст. 490 возврата не дают; КПН кооператива 6%."""
    assert input_vat_per_tonne(100000, True, "export_zero_rate") == 16000
    assert input_vat_per_tonne(100000, True, "procurement_org_apk") == 0
    assert input_vat_per_tonne(100000, True, "additional_credit_period") == 0
    from nk.applied.zerno.route import KPN_RECIPIENT
    assert KPN_RECIPIENT["farm_coop"] == 0.06 and KPN_RECIPIENT["farm_agri"] == 0.03


def test_a4_17_measure_d_pays_additional_credit_twice():
    """А4-17: НК ст. 490 п. 4 даёт продавцу дополнительный зачёт, мера D «снять 80%» при этом ведёт бюджет к -9 490 тг на тонну."""
    from nk.applied.zerno.vat_chain import deal2_measure_d
    d = deal2_measure_d()
    assert round(d['бюджет_сейчас']) == 3310 and round(d['бюджет_D']) == -9490 and round(d['доп_зачёт_хозяйства_490']) == 9490
    assert abs(d['бюджет_D_контроль']) < 1e-6          # контроль по цепочке: бюджет в нуле
    assert round(d['выигрыш_трейдера_D']) == 12800 and round(d['выигрыш_трейдера_D_контроль']) == 3310


def test_a4_17_d_variants_table():
    from nk.applied.zerno.scenarios import d_variants_rows
    full, ctrl = d_variants_rows()
    assert round(full["бюджет_ндс_тг"] / 1e9, 1) == 30.9 and round(ctrl["бюджет_ндс_тг"] / 1e9, 1) == 7.9
    assert full["следствие_допущения_на_тонны_с_зачётом_490_тг"] == full["бюджет_ндс_тг"]


def test_g4_26_min_rate_is_gap_over_pass_through():
    """Г4-26: минимальная ставка = разрыв цены / доля переноса; основной вариант доля мер A-D (0,25 x 0,8 = 0,2), второй вариант вся ставка в цену."""
    from nk.applied.zerno.scenarios import cut_to_min_rows, buyer_pass_through
    assert abs(buyer_pass_through() - 0.2) < 1e-12
    for pt in (None, 1.0):
        for row in cut_to_min_rows(pass_through=pt):
            assert abs(row["ставка_мин_тг_т"] - row["разрыв_цены_тг_т"] / row["доля_переноса"]) < 1e-6
    main = {r["маршрут"]: r for r in cut_to_min_rows()}
    # Г4-25 п. 1: Афганистан через Термез и Иран через Каспий вне программы (в перечне только транзит через Туркменистан), в таблице их нет
    assert "Афганистан, Термез-Хайратон" not in main and "Иран, Каспий Актау и Курык" not in main
    assert main["Иран через Туркменистан, Болашак-Серхетяка"]["ставка_мин_тг_т"] == 45693.0
    assert main["Чёрное море через Россию"]["ставка_мин_тг_т"] == 57116.25   # Г4-52: курс 456,93, цена элеватора 190: разрыв 20 и 25 долл. / 0,2


def test_g4_25_subsidised_flags_match_subsidii_list():
    """Г4-25 п. 1: флаг subsidised совпадает со списком направлений в docs/v4/zerno/subsidii.md: в программе (восемь направлений) только Иран транзитом через
    Туркменистан и Чёрное море через Россию; прямые поставки в Китай, Узбекистан, по Каспию и через Термез в перечне не названы."""
    from pathlib import Path
    from nk.applied.zerno.transport import ROUTES
    txt = Path("docs/v4/zerno/subsidii.md").read_text(encoding="utf-8").replace("\n", " ")
    assert "Прямые поставки в Китай, Узбекистан и по Каспию" in txt and "в перечне не названы" in txt
    assert "Туркменистан в Афганистан; Туркменистан в Иран" in txt
    assert {r.name for r in ROUTES if r.subsidised} == {"Иран через Туркменистан, Болашак-Серхетяка", "Чёрное море через Россию"}


def test_g4_27_d_deductible_switch_reduces_d_by_kpn():
    """Г4-27 п. 1, Р4.1.4-1: при чтении А (вычет по ст. 257) КПН 20% забирает выигрыш меры D: бюджет нетто 80% от брутто, меньше доп. тонн."""
    from nk.applied.zerno.scenarios import run, totals
    b = totals(run(d_deductible=False))["D"]; a = totals(run(d_deductible=True))["D"]
    assert abs(b["бюджет_ндс_нетто_тг"] - b["бюджет_ндс_тг"]) < 1
    assert round(a["бюджет_ндс_нетто_тг"] / 1e9, 1) == 24.7 and round(b["бюджет_ндс_нетто_тг"] / 1e9, 1) == 30.9
    assert a["доп_т"] < b["доп_т"]


def test_g4_23_refund_by_participant_art125_p3():
    """Г4-23 п. 1: НК ст. 125 п. 3 пп. 1) и пп. 3): возврата нет по счетам-фактурам заготовительной организации АПК и в периоде с дополнительным зачётом ст. 490 п. 4."""
    from nk.applied.zerno.vat_chain import refund_by_participant
    rows = refund_by_participant()
    zero = [r for r in rows if r['норма'].startswith('ст. 125 п. 3')]
    assert len(zero) == 3 and all(r['к_возврату_тг_т'] == 0.0 for r in zero)
    ok = [r for r in rows if r['норма'].startswith('ст. 125 п. 2')]
    assert [round(r['к_возврату_тг_т']) for r in ok] == [4138, 3200, 6325]


def test_tadat_p8_28_scoring():
    from nk.applied.intl.tadat import m2_two, dim1_score, dim2_score, kz_p8_28_law_only
    assert m2_two('D', 'C') == 'D+' and m2_two('C', 'D') == 'D+'
    assert m2_two('C', 'A') == 'B' and m2_two('A', 'A') == 'A' and m2_two('D', 'A') == 'C+' and m2_two('B', 'D') == 'C'
    assert dim1_score(True, True, True, True, True) == 'A' and dim1_score(True, True, True, False, False) == 'B'
    assert dim1_score(True, False, True, True, True) == 'C' and dim1_score(False, True, True, True, True) == 'D'
    assert [dim2_score(x) for x in (0.9, 0.8, 0.7, 0.69, None)] == ['A', 'B', 'C', 'D', 'D']
    assert kz_p8_28_law_only() == {'dim1': 'C', 'dim2': 'D', 'total': 'D+', 'total_if_dim2_A': 'B'}


def test_tadat_other_indicators():
    from nk.applied.intl.tadat import TADAT_OTHER, tadat_other_summary, m2_two
    assert TADAT_OTHER['P7-23'][0] == m2_two('B', 'D') == 'C'
    assert TADAT_OTHER['P5-16'][0] == 'C'
    summ = tadat_other_summary()
    assert summ['law_graded'] == ['P5-16', 'P7-23']
    assert 'P4-14' in summ['no_data'] and 'P7-25' in summ['no_data']
    assert set(TADAT_OTHER) == {'P4-12', 'P4-13', 'P4-14', 'P5-15', 'P5-16', 'P5-17', 'P5-18', 'P7-23', 'P7-24', 'P7-25'}


def test_g4_52_kzt_rate_and_elevator_price_sensitivity():
    """Г4-52: курс 456,93 (НБРК, итог ноября 2026); минимальные ставки при цене элеватора 190 и при закупочной цене Продкорпорации 201,3 долл./т (92 тыс. тг/т) и 252."""
    from nk.applied.zerno.transport import ROUTES, at_elevator_price, min_subsidy_tg, KZT_PER_USD
    assert KZT_PER_USD == 456.93
    r = {x.name: x for x in ROUTES}
    assert [round(min_subsidy_tg(x)) for x in ROUTES] == [0, 0, 4569, 9139, 0, 11423]
    assert [round(min_subsidy_tg(x)) for x in at_elevator_price(201.3)] == [5163, 5163, 9733, 14302, 5163, 16587]
    assert [round(min_subsidy_tg(x)) for x in at_elevator_price(252.0)] == [28330, 28330, 32899, 37468, 28330, 39753]
    assert round(92000 / KZT_PER_USD, 1) == 201.3 and round(115000 / KZT_PER_USD) == 252
    assert r["Китай, Достык и Алтынколь"].elevator_usd == 190     # база остаётся 190: с доводом (закупочная цена выше рыночной), диапазон 160-252
