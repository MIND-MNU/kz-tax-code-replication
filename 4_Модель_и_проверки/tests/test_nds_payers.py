import pytest
from nk.nds import payers as V


def test_payer_and_registration():
    assert V.is_vat_payer(registered=True) and V.is_vat_payer(importer=True) and V.is_vat_payer(foreign_conditional=True) and not V.is_vat_payer()
    assert V.must_register(43_250_001) and not V.must_register(43_250_000)
    assert V.OBJECTS == ('taxable_turnover', 'taxable_import')


def test_goods():
    assert V.is_goods('equipment') and V.is_goods('intangible')
    for k in ('works', 'services', 'money', 'advance', 'digital_asset'):
        assert not V.is_goods(k)


def test_turnover_class():
    assert V.turnover_class('sale') == 'taxable'
    for kw in ({'exempt': True}, {'place_in_kz': False}, {'special_regime': True}, {'gambling': True}, {'lottery': True}):
        assert V.turnover_class('sale', **kw) == 'non_taxable'
    assert V.turnover_class('nonresident_purchase') == 'taxable'
    assert V.turnover_class('remaining_goods') == 'taxable' and V.turnover_class('remaining_goods', goods_under_474=True) == 'non_taxable'
    with pytest.raises(ValueError):
        V.turnover_class('x')


def test_import():
    assert V.taxable_import(True) and not V.taxable_import(True, exempt=True) and not V.taxable_import(False)


def test_a97_remaining_goods_and_leasing():
    from nk.nds.payers import turnover_class
    assert turnover_class('remaining_goods', nds_credited_on_purchase=False) == 'non_taxable'
    assert turnover_class('remaining_goods', reorganized_into_payers=True) == 'non_taxable'
    assert turnover_class('remaining_goods') == 'taxable'
    assert turnover_class('sale', exempt=True) == 'non_taxable'
    assert turnover_class('sale', exempt=True, leasing_exempt_condition_213_failed=True) == 'taxable'
