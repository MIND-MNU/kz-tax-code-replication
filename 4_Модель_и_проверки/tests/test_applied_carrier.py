"""12.12: автоперевозчик, нулевая ставка и транспортный налог (НК ст. 468, 503, 565)."""
from nk.applied.carrier.model import burden, transport_tax, truck_year, is_international


def test_zero_rate_legs_and_art_468_p2():
    assert is_international('export_single') and is_international('export_to_border') and is_international('import_cross_border')
    assert not is_international('import_after_border') and not is_international('domestic')       # п. 2: после границы другим перевозчиком международной нет
    z, d = burden('import_cross_border'), burden('import_after_border')
    assert z['vat_net'] == -80_000 and z['price_buyer'] == 1_000_000
    assert d['vat_net'] == 80_000 and d['price_buyer'] == 1_160_000
    assert d['vat_net'] - z['vat_net'] == 160_000                                                  # Н4.12-1


def test_no_documents_no_zero_rate():
    b = burden('export_single', docs_ok=False)                                                      # ст. 468 п. 4: без ТТН нулевой ставки нет
    assert not b['zero'] and b['vat_out'] == 160_000


def test_transport_tax_top_step_is_flat():
    assert transport_tax(1.0) == 12_975 and transport_tax(5.0) == 30_275
    assert transport_tax(5.1) == transport_tax(20.0) == transport_tax(40.0) == 38_925               # 9 МРП x 4 325
    y = truck_year('export_single', refund_delay_days=168)
    assert round(y['refund']) == 2_400_000 and round(y['locked_avg']) == 1_104_658
    assert round(truck_year('export_single', refund_share=0.6)['refund']) == 1_440_000       # возврат по удельному весу физического объёма (ст. 126 п. 2 ч. 2) and abs(y['tt_share'] - 0.0013) < 1e-4
