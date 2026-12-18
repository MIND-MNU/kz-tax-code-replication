from nk.analysis.poisk_doli import dividend_vs_sale, summary
from nk.ipn.other import ipn_dividends


def test_dividend_vs_sale_rules():
    r = dividend_vs_sale(400_000_000.0)
    assert r['net'] == 320_000_000.0 and r['div_tax'] == 16_000_000.0 and r['sale_tax'] == 0.0 and r['saving'] == 16_000_000.0
    assert dividend_vs_sale(400_000_000.0, years_held=3.0)['sale_tax'] == 46_161_875.0     # ровно три года: «более трёх лет» не выполнено
    assert dividend_vs_sale(400_000_000.0, redeemed_by_company=True)['saving'] == 0.0      # ст. 13 п. 2 пп. 5)
    assert dividend_vs_sale(400_000_000.0, subsoil_share=0.6)['sale_tax'] > 0
    big = dividend_vs_sale(6_590_557_512.0)
    assert round(big['div_tax'], 2) == round(49_737_500 + 0.15 * (big['net'] - 994_750_000), 2) == round(ipn_dividends(big['net']), 2)


def test_summary_shape():
    s = summary()
    assert s['n_sample'] == 128 and s['n_pos'] == 122 and round(s['max_saving']) == 691_391_901


def test_reading_switch_and_once():
    from nk.analysis.poisk_doli import summary_once, summary_readings
    a = dividend_vs_sale(400_000_000.0, reading='A', buyer='own')
    b = dividend_vs_sale(400_000_000.0, reading='B', buyer='own')
    c = dividend_vs_sale(400_000_000.0, reading='B', buyer='third')
    assert a['saving'] == 16_000_000.0 and b['saving'] == 0.0 and c['saving'] == 16_000_000.0
    # один раз: прибыль трёх лет разом, дивиденд по шкале с 5% до 994 750 000 и 15% выше
    o = dividend_vs_sale(400_000_000.0, years_accumulated=3.0)
    assert o['net'] == 960_000_000.0 and o['div_tax'] == 48_000_000.0
    assert round(summary_once()["once_bn"], 1) == 2803.5 and summary_readings()['B_own'] == 0.0
