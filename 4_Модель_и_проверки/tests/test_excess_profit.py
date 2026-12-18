from datetime import date
import pytest
from nk.subsoil.excess_profit import *


def test_payer():
    assert is_payer() and not is_payer(contract_art755_stable=True) and not is_payer(solid_only=True) and not is_payer(underground_structures=True)


def test_income_chain():
    assert gross_income(100, 50, 30) == 180 and gross_income(100, 50, 30, deducted_assets_cost=False, art250_254_regular=20) == 170
    assert deductions(60, 20) == 80 and deductions(60, 20, one_time_2018=5, year=2018) == 85 and deductions(60, 20, one_time_2018=5) == 80
    assert deductions(60, 20, shared_assets_cost=10, contract_direct_share=0.3) == 83 and deductions(60, 20, overlap=4) == 76
    assert taxable_income(100, 40) == {'taxable': 60, 'carry_out': 0.0}
    assert taxable_income(100, 130) == {'taxable': 0.0, 'carry_out': 30}
    assert taxable_income(100, 40, carry_in=70) == {'taxable': 0.0, 'carry_out': 10}
    assert kpn_on_contract(100, 10, 20) == 14 and kpn_on_contract(10, 0, 50) == 0
    assert pe_net_income_tax(200) == 30
    assert net_income(100, 20) == 80 and net_income(100, 20, 15, True) == 65 and net_income(100, 20, 15, False) == 80


def test_tax_scale():
    r = tax(200, 100)
    assert r['parts'] == pytest.approx([25, 5, 10, 10, 10, 10, 130])
    assert r['tax'] == pytest.approx(92.5) and r['object'] == 175
    assert sum(r['parts']) == pytest.approx(200)
    assert tax(25, 100)['tax'] == 0                      # весь доход на уровне 1
    assert tax(30, 100)['tax'] == pytest.approx(0.5)     # 5 на уровне 2 по 10%
    assert tax(70, 100)['tax'] == pytest.approx(0.5 + 2 + 3 + 4 + 5)
    assert tax(70.01, 100)['tax'] == pytest.approx(14.5 + 0.01 * 0.6)
    assert tax(-5, 100)['tax'] == 0
    assert tax(100, 0)['tax'] == pytest.approx(60)       # Н2-4-27: нулевые вычеты - 60% с первого тенге
    assert tax(10, 100)['tax'] == 0 and tax(10, 100)['object'] == 0


def test_monotone_in_net_income():
    last = -1.0
    for n in range(0, 400, 7):
        t = tax(float(n), 100.0)['tax']
        assert t >= last
        last = t


def test_period_and_dates():
    assert tax_period(date(2026, 3, 1), None, 2026) == (date(2026, 3, 1), date(2026, 12, 31))
    assert tax_period(date(2020, 1, 1), date(2026, 6, 30), 2026) == (date(2026, 1, 1), date(2026, 6, 30))
    assert tax_period(date(2026, 3, 1), date(2026, 9, 1), 2026) == (date(2026, 3, 1), date(2026, 9, 1))
    assert tax_period(date(2027, 1, 1), None, 2026) is None
    # было 10.04.2027 (суббота), по норме перенос на 12.04.2027 (НК ст. 810, ст. 64 п. 2 ч. 2)
    assert return_due(2026) == date(2027, 3, 31) and payment_due(2026) == date(2027, 4, 12)
