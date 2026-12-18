"""Е3-30: пробы у порогов, которых нет в основной «неудобной» популяции."""
from nk.analysis import awkward_probes as a


def test_sn_floor_probes_object_at_14_mrp():
    r = {x['f']: x for x in a.sn_floor_probes()}
    assert abs(r[1.0]['object_after_opv_vosms'] - 14 * 4325) < 0.01 and abs(r[1.0]['wage_month'] - 68806.82) < 0.01
    # ниже порога по объекту: Р-19 Б берёт 14 МРП (3633), Р-19 А считает от объекта (3596,67): разница 36,33 тг в месяц, 435,96 в год
    assert r[0.99]['sn_month_B'] == 3633.0 and abs(r[0.99]['sn_month_A'] - 3596.67) < 0.01
    assert abs(r[1.01]['sn_month_B'] - 0.06 * r[1.01]['object_after_opv_vosms']) < 0.01


def test_sale_term_probes_under_one_year_taxed():
    t = {x['held_years']: x['taxable'] for x in a.sale_term_probes()}
    assert t[0.5] and t[0.99] and not t[1.0] and not t[1.99] and not t[2.0]


def test_opvr_floor_probes():
    r = {x['gross_month']: x['opvr_month'] for x in a.opvr_floor_probes()}
    assert r[85000 - 4325] == r[85000] == 2975.0 and r[85001] > 2975.0


def test_immigrant_probes_fixed_part_and_falling_rate():
    """НК ст. 411 п. 4, ст. 412 п. 4: до 54 МРП в месяц налог одинаков 4 МРП x 12 = 207 600; эффективная ставка к фактическому доходу падает с 13,33% (30 МРП) до 7,41% (54 МРП)."""
    r = {x['mrp_per_month']: x for x in a.immigrant_probes()}
    assert r[30]['tax_year'] == r[40]['tax_year'] == r[54]['tax_year'] == 207600.0
    assert round(r[30]['tax_year'] / (30 * 4325 * 12), 4) == 0.1333 and round(r[54]['eff_rate'], 4) == 0.0741
    assert abs((r[60]['tax_year'] - r[54]['tax_year']) - 0.1 * 6 * 4325 * 12) < 0.01
    mzp = r[round(85000 / 4325, 4)]   # заработок на уровне МЗП: налог тот же, 20,35% дохода (решение владельца 13.12.2026)
    assert mzp['income_month'] == 85000 and mzp['tax_year'] == 207600.0 and round(mzp['tax_year'] / (85000 * 12), 4) == 0.2035


def test_practice_probes_flat_9_from_first_tenge():
    """НК ст. 363 пп. 2): 9% с первого тенге в варианте А (код); при вычете 360 МРП (вариант Б, ст. 401, 403) разница 140 130 тг в год."""
    r = {x['mrp_per_month']: x for x in a.practice_probes()}
    # Г3-29: ст. 405 п. 1 пп. 3), 411 п. 1, 412 п. 2: 9% облагаемой суммы после вычетов (социальные платежи, базовый 360 МРП)
    assert r[1]['practice_ipn_year'] == 0.0 and r[14]['practice_ipn_year'] == 0.0 and r[25]['practice_ipn_year'] == 0.0
    # А3-41 п. 6: 60 МРП в месяц: 3 114 000 - ОПВ 311 400 - ВОСМС 71 400 (5% от 1,4 МЗП) - базовый 1 557 000 = 1 174 200; 9% = 105 678
    assert r[60]['practice_ipn_year'] == 105678.0
    assert r[100]['practice_ipn_year'] == 273834.0 and r[300]['practice_ipn_year'] == 1114614.0


def test_ep_probes_variants():
    """НК ст. 822, Р-11: вариант А плоские 24,8%, В и С снижают ставку выше потолков; на 7 МЗП все три совпадают."""
    r = {x['mzp_multiple']: x for x in a.ep_probes()}
    assert r[1]['rate_A'] == r[1]['rate_B'] == 0.248 and r[7]['total_A'] == r[7]['total_B'] == r[7]['total_C']
    assert r[100]['rate_C'] < r[100]['rate_B'] < r[100]['rate_A']
