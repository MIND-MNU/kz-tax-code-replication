"""Тесты НК ст. 826, 827."""
from datetime import date
import pytest
from nk.ecom import foreign_vat as e


def test_826():
    assert e.payer_status(True, False) and not e.payer_status(True, True) and not e.payer_status(False, False)
    assert e.kz_buyer(residence_kz=True) and e.kz_buyer(bank_or_emoney_operator_in_kz=True) and e.kz_buyer(ip_address_kz=True) and e.kz_buyer(phone_country_code_kz=True) and not e.kz_buyer()
    assert not e.invoice_required()
    assert e.vat_excluded(1000) == 1000 and e.vat_excluded(1000, 300) == 700 and e.vat_excluded(1000, 2000) == 0 and e.vat_excluded(1000, 0, True) == 0


def test_827():
    assert e.vat_amount(10_000_000) == pytest.approx(1_600_000)
    assert e.to_tenge(100, 500.25) == 50_025
    assert e.payment_deadline(1, 2026) == date(2026, 5, 25) and e.payment_deadline(2, 2026) == date(2026, 8, 25)
    assert e.payment_deadline(3, 2026) == date(2026, 11, 25) and e.payment_deadline(4, 2026) == date(2027, 2, 25)
    assert e.turnover_date(date(2026, 3, 3)) == date(2026, 3, 3) and e.refundable(500) == 0
