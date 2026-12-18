"""В3-34 п. 3 (запуск 26 исполнителя 7): выжившие мутанты nk/ipn/self_declared.py (прогон 07.12.2026: 115 мест, 21 выжил).
Границы и нулевые значения по нормам НК ст. 405, 413-417."""
from datetime import date

from nk.ipn.self_declared import (cfc_direct_indirect_credit, cfc_foreign_credit, cfc_max_effective_rate_credit, cfc_kz_credit_414, cfc_kz_withholding_credit,
                                  cfc_kz_withholding_credit_pp1, ipn_payable, must_file_declaration, recognition_date, tax_period)


def test_405_p2_transition_boundary():
    # ст. 405 п. 2 ч. 2: подлежало получению до 01.01.2026, не получено до этой даты (получено 01.01.2026 и позже), признано по прежнему закону: повторно не признаётся
    assert recognition_date('other', due=date(2025, 12, 31), paid=date(2026, 1, 1), recognized_before_2026=True) is None
    assert recognition_date('other', due=date(2025, 12, 31), paid=date(2025, 12, 31), recognized_before_2026=True) == date(2025, 12, 31)
    assert recognition_date('other', due=date(2026, 1, 1), paid=date(2026, 1, 1), recognized_before_2026=True) == date(2026, 1, 1)   # due не раньше 2026: не переходный случай
    assert recognition_date('other', due=date(2025, 12, 31), paid=date(2026, 1, 1)) == date(2026, 1, 1)


def test_413_p2_boundaries():
    assert cfc_foreign_credit(1000, 1.0, 10.0) == 0.0 and cfc_foreign_credit(1000, 1.0, 9.9) == 1000 * 9.9 / 100   # «менее 10%»
    assert cfc_foreign_credit(0, 1.0, 5.0) == 0.0 and cfc_foreign_credit(-5, 1.0, 5.0) == 0.0
    assert cfc_foreign_credit(1000, 1.0, 0.0) == 0.0 and cfc_foreign_credit(1, 1.0, 0.5) == 0.005   # ставка 0 даёт 0, не граница ошибки
    assert cfc_direct_indirect_credit(-5, 0) == 0.0 and cfc_direct_indirect_credit(10, -3) == 10 and cfc_direct_indirect_credit(10, 20) == 30


def test_414_boundaries():
    assert cfc_kz_withholding_credit(1000, 10.0, 5.0) == 0.0          # Ск менее 10%: 10 не входит
    assert cfc_kz_withholding_credit(1000, 5.0, 5.0) == 0.0           # Ск больше Сэ строго
    assert cfc_kz_withholding_credit(1000, 9.0, 5.0) == 40.0
    assert cfc_kz_withholding_credit_pp1(-100, 5.0) == 0.0 and cfc_kz_withholding_credit_pp1(100, 5.0) == 100
    assert cfc_kz_credit_414(0, 1000, 9.0, 5.0, applies_413_p2=True, documents=False) == 0.0
    assert cfc_kz_credit_414(0, 1000, 9.0, 5.0, applies_413_p2=True, documents=True) == 40.0 and cfc_kz_credit_414(0, 1000, 9.0, 5.0) == 0.0


def test_412_p3_floor_exact():
    assert ipn_payable(100, 100) == 0.0 and ipn_payable(100, 60, 30, 10) == 0.0 and ipn_payable(100, 50, 30, 10) == 10
    assert ipn_payable(100) == 100 and ipn_payable(100, kpn_credit=40) == 60 and ipn_payable(100, withheld_at_source=25) == 75
    assert ipn_payable(100, foreign_credit=10) == 90


def test_415_period_bounds():
    assert tax_period(date(2026, 1, 1), registered=date(2026, 1, 1)) == (date(2026, 1, 1), date(2026, 12, 31))
    assert tax_period(date(2026, 1, 1), registered=date(2026, 3, 1)) == (date(2026, 3, 1), date(2026, 12, 31))
    assert tax_period(date(2026, 1, 1), deregistered=date(2026, 12, 31)) == (date(2026, 1, 1), date(2026, 12, 31))
    assert tax_period(date(2026, 1, 1), deregistered=date(2026, 6, 30)) == (date(2026, 1, 1), date(2026, 6, 30))


def test_417_defaults_and_8500_boundary():
    assert must_file_declaration() is False                            # все значения по умолчанию нулевые
    mrp = 4325
    assert must_file_declaration(worker_scale_income=8500 * mrp) is False          # «более 8500 МРП»: ровно 8500 не входит
    assert must_file_declaration(worker_scale_income=8500 * mrp + 1) is True
    assert must_file_declaration(worker_scale_income=8500 * mrp + 1, worker_income_only_source_at_agent=True) is False
    assert must_file_declaration(worker_scale_income=8500 * mrp - 1) is False       # умножение, не деление
    assert must_file_declaration(self_income_non_business=0.001) is True
    assert must_file_declaration(acquisitions_total=20000 * mrp) is False and must_file_declaration(acquisitions_total=20000 * mrp + 1) is True
    assert must_file_declaration(foreign_account_amount=1000 * mrp) is False and must_file_declaration(foreign_account_amount=1000 * mrp + 1) is True


def test_413_p2_ch3_max_rate():
    assert cfc_max_effective_rate_credit(1000, 1.0, []) == 0.0                       # ставок нет: ровно 0
    assert cfc_max_effective_rate_credit(1000, 0.5, [2.0, 8.0, 5.0]) == 1000 * 0.5 * 8.0 / 100   # берётся максимум
