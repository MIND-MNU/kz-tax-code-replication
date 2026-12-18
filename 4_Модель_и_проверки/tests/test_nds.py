import pytest
from nk.nds.core import *
A = pytest.approx


def test_threshold():
    assert reg_threshold() == 43250000          # 10 000 x 4325
    assert not must_register(43250000)
    assert must_register(43250001)


def test_rates():
    assert vat_rate() == 0.16 and vat_rate('reduced', 2026) == 0.05 and vat_rate('reduced', 2027) == 0.10
    assert vat_rate('zero') == 0 and vat_rate('press') == 0.10


def test_simple_period():
    # 100 000 000 x 16% = 16 000 000, зачёт 9 000 000 -> 7 000 000
    r = vat_period(turnover_std=100e6, credit=9e6)
    assert r.accrued == A(16e6) and r.payable == A(7e6)


def test_exporter_refund():
    # экспорт 100 000 000 по 0%, зачёт 5 000 000: к возмещению 5 000 000
    r = vat_period(turnover_zero=100e6, credit=5e6)
    assert r.payable == A(-5e6)


def test_proportional():
    # облагаемый 60 000 000, необлагаемый 40 000 000, зачёт 10 000 000: разрешено 6 000 000, не разрешено 4 000 000
    r = vat_period(turnover_std=60e6, exempt_turnover=40e6, credit=10e6)
    assert r.credit_allowed == A(6e6) and r.credit_not_allowed == A(4e6)
    assert r.payable == A(9.6e6 - 6e6)


def test_only_exempt():
    r = vat_period(exempt_turnover=10e6, credit=1e6)
    assert r.credit_allowed == 0 and r.payable == 0


def test_no_turnover():
    assert vat_period(credit=1e6).credit_allowed == 1e6


def test_reduced():
    assert vat_period(turnover_reduced=100e6, year=2026).accrued == A(5e6)
    assert vat_period(turnover_reduced=100e6, year=2027).accrued == A(10e6)


def test_a98_clauses():
    from nk.nds.turnover import is_sale_turnover, is_not_sale_453, attorney_turnover, place_of_service_in_kz
    assert not is_sale_turnover('loss_in_free_zone', acquired_without_vat=False)
    assert not is_sale_turnover('loss_in_free_zone', goods_474=True)
    assert is_sale_turnover('loss_in_free_zone')
    assert not is_not_sale_453('tolling_shipment', exported_in_tolling_procedure=False)
    assert is_not_sale_453('tolling_shipment')
    assert attorney_turnover('sale_for_principal', nonresident_principal_not_payer=True)
    assert not attorney_turnover('transfer_to_principal', nonresident_principal_not_payer=True)
    assert place_of_service_in_kz('consulting', nonresident_pe_to_kz_taxpayer=True, ancillary_main_in_kz=False)
