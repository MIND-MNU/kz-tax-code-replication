import pytest
from nk.kpn.rules import KPN_OBJECTS, is_kpn_payer, nod_or_loss
from nk.kpn.core import LossBook, kpn_year


def test_payers():
    assert is_kpn_payer('legal_resident') and is_kpn_payer('nonresident_pe')
    assert not is_kpn_payer('state_institution')
    with pytest.raises(ValueError):
        is_kpn_payer('individual')
    assert len(KPN_OBJECTS) == 4


def test_nod_formula():
    assert nod_or_loss(1000, 100, 20, 600, -30) == (290, 0)        # 1000-100+20-600-30
    assert nod_or_loss(500, 0, 0, 800) == (0, 300)
    assert nod_or_loss(500, 0, 0, 500) == (0, 0)


def test_nod_matches_kpn_year():
    book = LossBook()
    r = kpn_year(1000, 600, 0, book)
    assert r.taxable == 400 and r.kpn == pytest.approx(80)
