"""А3-96 п. 4, строка 902: пример по ст. 548 п. 2 (виноматериал, 1 000 л напитка 40 %)."""
from nk.excise.tax import excise_amount, rate


def test_a396_p4_wine_must_example():
    assert rate(8) == 2805 and rate(10) == 187 and rate(11) == 1
    calc = excise_amount(8, 1000, abv_share=0.4)
    assert calc == 1122000
    ded10 = excise_amount(10, 300)
    ded11 = excise_amount(11, 300)
    assert ded10 == 56100 and ded11 == 300
    assert round(ded10 / calc * 100, 1) == 5.0
    assert round(ded11 / calc * 100, 2) == 0.03
