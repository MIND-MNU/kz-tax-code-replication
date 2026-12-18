import math
from nk.applied.zoloto.model import Miner, burden, mineral_tax, gold_value
from nk.applied.zoloto import run


def test_old_licence_ndpi_rate_by_price_whole_base():
    # НК ст. 781 п. 1 пп. 3): до 2 800 включительно 7,5%, свыше 2 800 до 3 000 8%, свыше 3 800 11% на всю стоимость
    for p, r in ((2800, .075), (2800.01, .08), (3000, .08), (3000.01, .085), (3800, .10), (3800.01, .11)):
        m = Miner(oz=1000, price_usd=p)
        assert math.isclose(mineral_tax(m)[0], gold_value(m) * r)


def test_cliff_at_2800_net_profit_falls_when_price_rises():
    a, b = burden(Miner(oz=50_000, price_usd=2800)), burden(Miner(oz=50_000, price_usd=2800.01))
    assert math.isclose(b['налог на недра'] - a['налог на недра'], 0.08 * 50_000 * 2800.01 * 500 - 0.075 * 50_000 * 2800 * 500)
    assert b['чистая прибыль'] < a['чистая прибыль']      # +0,01 доллара цены: прибыль меньше на 279 816 000 тг


def test_kpn_deducts_mineral_tax_art272():
    b = burden(Miner(oz=50_000, price_usd=2800))
    assert math.isclose(b['КПН'], 0.2 * (b['выручка'] - b['затраты'] - b['налог на недра']))
    assert math.isclose(b['всего'], b['налог на недра'] + b['КПН'])


def test_new_licence_royalty_flat_by_product_not_price():
    for prod, r in (('metal', .07), ('concentrate', .10), ('ore', .13)):
        for p in (1800, 5000):
            m = Miner(oz=1000, price_usd=p, licence='new', product=prod, payable=0.85 if prod != 'metal' else 1.0)
            assert math.isclose(mineral_tax(m)[0], 1000 * p * 500 * r)   # Г4-13: база по котировке без payable (ст. 793 п. 2)


def test_royalty_vs_ndpi_inversion_by_stage():
    # метал 7% ниже наименьшей ставки НДПИ 7,5%; руда 13% выше наибольшей 11%
    for p in (1800, 2800, 3800.01, 5000):
        old = mineral_tax(Miner(oz=1, price_usd=p))[0]
        assert mineral_tax(Miner(oz=1, price_usd=p, licence='new', product='metal'))[0] < old
        assert mineral_tax(Miner(oz=1, price_usd=p, licence='new', product='ore'))[0] > old


def test_royalty_base_reading_exchange_vs_sale_discount():
    a = mineral_tax(Miner(oz=1000, price_usd=2800, licence='new', product='concentrate', payable=.85, sale_discount=.1))[0]
    b = mineral_tax(Miner(oz=1000, price_usd=2800, licence='new', product='concentrate', payable=.85, sale_discount=.1, coef_gold_royalty_base='sale'))[0]
    assert math.isclose(b / a, 0.9 * 0.85)   # Б: цена сделки с payable и скидкой (п. 1), А: котировка без payable (п. 2)


def test_royalty_floor_cost_times_1_2_in_sale_reading():
    m = Miner(oz=1000, price_usd=1000, cost_usd=1600, licence='new', coef_gold_royalty_base='sale')
    assert math.isclose(mineral_tax(m)[0], 0.07 * 1000 * 1600 * 1.2 * 500)   # ст. 793 п. 1: не ниже себестоимости x 1,2


def test_run_writes_tables(tmp_path, monkeypatch):
    monkeypatch.setattr(run, 'OUT', tmp_path)
    run.main()
    assert (tmp_path / 'obryvy.csv').exists() and (tmp_path / 'setka_cena.csv').exists()


def test_g4_13_check_values_50000_oz_2800():
    from nk.applied.zoloto.model import burden
    c = burden(Miner(oz=50_000, price_usd=2800, licence='new', product='concentrate', payable=.85))
    o = burden(Miner(oz=50_000, price_usd=2800, licence='new', product='ore', payable=.85))
    assert round(c['налог на недра']) == 7_000_000_000 and round(c['всего']) == 9_500_000_000
    assert round(o['налог на недра']) == 9_100_000_000 and round(o['всего']) == 11_180_000_000
    b = mineral_tax(Miner(oz=50_000, price_usd=2800, licence='new', product='concentrate', payable=.85, sale_discount=.1, coef_gold_royalty_base='sale'))[0]
    a = mineral_tax(Miner(oz=50_000, price_usd=2800, licence='new', product='concentrate', payable=.85, sale_discount=.1))[0]
    assert round(a) == 7_000_000_000 and a > b
