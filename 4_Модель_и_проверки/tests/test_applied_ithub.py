"""12.10: IT-компания с иностранными заказчиками, участник «Астана Хаб» (НК ст. 17, 459, 474 пп. 34), ст. 738-741)."""
from nk.applied.ithub.model import burden


def test_hub_hundred_million_case():
    b = burden('hub', 100e6, 0.6, 'maintenance')
    assert round(b['tax']) == 12_228_302 and b['vat'] == 0 and round(b['profit_side']) == 2_000_000     # КПН 0, дивиденды 5% с 40 млн
    assert burden('hub', 100e6, 0.6, 'development')['tax'] == b['tax']                                   # освобождение от НДС, вид услуги не важен


def test_vat_on_development_only_for_general_regime_above_threshold():
    dev, mnt = burden('general', 100e6, 0.6, 'development'), burden('general', 100e6, 0.6, 'maintenance')
    assert round(dev['vat']) == 13_793_103 and mnt['vat'] == 0                                           # НК ст. 459 п. 2 пп. 4) и пп. 5)
    assert dev['tax'] - mnt['tax'] > 10_000_000
    # ниже порога НДС (10 000 МРП = 43 250 000, строго больше) налога нет, выше появляется
    assert burden('general', 43_250_000, 0.6, 'development')['vat'] == 0 and burden('general', 43_250_001, 0.6, 'development')['vat'] > 0
    # упрощёнка не плательщик НДС (ст. 722 п. 4 пп. 2))
    assert burden('simplified', 100e6, 0.6, 'development')['vat'] == 0


def test_ordering_and_limit():
    for R in (30e6, 100e6, 1000e6):
        h, g, s = (burden(f, R, 0.6, 'maintenance')['share'] for f in ('hub', 'general', 'simplified'))
        assert h < s < g
    assert burden('simplified', 3e9, 0.6, 'maintenance') is None                                        # выше 600 000 МРП упрощёнка закрыта


def test_dev_place_variant_b_removes_vat():
    a, b = burden('general', 100e6, 0.6, 'development'), burden('general', 100e6, 0.6, 'development', dev_place='B')
    assert a['vat'] > 0 and b['vat'] == 0 and b['tax'] == burden('general', 100e6, 0.6, 'maintenance')['tax']    # Р4.10-1: вариант Б и В снимают НДС


def test_dev_place_rejects_typo():
    import pytest
    from nk.applied.ithub.model import burden
    with pytest.raises(ValueError):
        burden('general', 100e6, service='development', dev_place='a')
