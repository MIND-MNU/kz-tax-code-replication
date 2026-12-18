from decimal import Decimal
from nk.analysis.forma_590_03 import rate_law, rate_form, tax_law, tax_form


def test_n35_29_rounding_of_rate_in_form_590_03():
    """В3-71: ставка 0,001 МРП = 4,325 тг, форма 4,33; водоканал 100 000 000 куб. м: 432 500 000 против 433 000 000."""
    assert rate_law(2) == Decimal('4.325') and rate_form(2) == Decimal('4.33')
    assert rate_law(1) == Decimal('12.975') and rate_form(1) == Decimal('12.98')
    assert rate_law(4) == Decimal('21.625') and rate_form(4) == Decimal('21.63')
    assert rate_law(3) == rate_form(3) == Decimal('1081.25') and rate_law(5) == rate_form(5) == 4325
    assert tax_law(2, 100_000_000) == 432_500_000 and tax_form(2, 100_000_000) == 433_000_000
    F = open('sources/forms/formy_nalogovoy_otchetnosti_rus.txt', encoding='utf-8').read()
    assert F.count('Данная ставка, округляется до двух знаков после запятой') == 5
    T = open('sources/nk/st_0786.txt', encoding='utf-8').read()
    assert '0,003' in T and '0,001' in T and '0,005' in T
