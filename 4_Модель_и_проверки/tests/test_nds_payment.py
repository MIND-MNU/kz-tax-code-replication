from datetime import date
import pytest
from nk.nds.payment import *


def test_rates_503():
    assert rate('std') == 0.16 and rate('reduced', 2026) == 0.05 and rate('reduced', 2027) == 0.10
    assert rate('press') == 0.10 and rate('zero') == 0
    assert zero_rate_effective(True) == 0 and zero_rate_effective(False) == 0.16
    assert deregistration_rate('inventory', 0.16, 0.12) == 0.16
    assert deregistration_rate('fixed_asset', 0.16, 0.12) == 0.12
    with pytest.raises(ValueError):
        rate('x')


def test_calc_502():
    acc = vat_accrued(turnover_taxable=1000, turnover_reduced=100, turnover_press=50, adjustments_464_465=-100, year=2026)
    assert acc == pytest.approx(0.16 * 900 + 0.05 * 100 + 0.10 * 50)
    assert vat_to_pay(154, 100, 20) == 34
    assert vat_to_pay(100, 150) == -50
    assert vat_for_nonresident(1000) == 160


def test_period_and_dates_504_506():
    assert tax_period(date(2026, 5, 3)) == (2026, 2) and tax_period(date(2026, 12, 31)) == (2026, 4)
    assert declaration_window((2026, 1)) == (date(2026, 4, 15), date(2026, 5, 15))
    assert declaration_window((2026, 4)) == (date(2027, 1, 15), date(2027, 2, 15))
    assert payment_due((2026, 1)) == date(2026, 5, 25)
    assert payment_due((2026, 4)) == date(2027, 2, 25)
    assert payment_due((2026, 2), 'import') is None
    assert payment_due((2026, 2), 'liquidation', date(2026, 7, 1)) == date(2026, 7, 13)  # было 11.07.2026 (суббота): срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)
    assert declaration_required(True) and not declaration_required(False) and not declaration_required(True, 2)


def test_offset_method_508_509():
    assert offset_method_applies('equipment', True)
    assert not offset_method_applies('equipment', False)
    assert not offset_method_applies('equipment', True, intended_for_resale_or_intl_leasing=True)
    assert offset_method_applies('aircraft', True, intended_for_resale_or_intl_leasing=True, for_finance_lease=True)
    assert not offset_method_applies('aircraft', True, intended_for_resale_or_intl_leasing=True, for_finance_lease=True, international_lease=True)   # ст. 508 п. 2 пп. 2)
    assert offset_method_applies('spare_parts_2_6', True, intended_for_resale_or_intl_leasing=True, spare_part_for_listed_agri_machinery=True)
    assert not offset_method_applies('cattle', True, in_government_list=False)
    with pytest.raises(ValueError):
        offset_method_applies('cars', True)
    assert use_period_months() == 60 and use_period_months(poultry=True) == 18
    assert offset_violation(24, True)
    assert not offset_violation(60, True) and not offset_violation(24, False)
    assert not offset_violation(24, True, forced_slaughter_or_natural_loss=True)
    assert not offset_violation(24, True, accident_written_off=True)
    assert import_vat_on_sale_after_period(59) and not import_vat_on_sale_after_period(60)
    assert offset_vat_reflection(100) == (100, 100)
    assert finance_lease_of_offset_goods_exempt() and eaeu_offset_without_actual_payment(True) and not eaeu_offset_without_actual_payment(False)


def test_budget_510():
    assert excess_offsettable_against('domestic_vat')
    assert not excess_offsettable_against('import_vat') and not excess_offsettable_against('nonresident_services')
    assert excess_written_off_on_deregistration(False) and excess_written_off_on_deregistration(True, True)
    assert not excess_written_off_on_deregistration(True, False)


def test_a54_adjustments_by_rate_and_misc():
    # ст. 502 п. 2: возврат лекарств 1 000 000 в 2026: минус 50 000
    assert vat_accrued(adjustments_reduced=-1_000_000, year=2026) == pytest.approx(-50_000)
    assert vat_accrued(adjustments_464_465=-1_000_000) == pytest.approx(-160_000)
    assert rate('reduced', 2030) == 0.10                       # ст. 503 п. 2: 10% с 2027 бессрочно
    # ст. 506 ч. 2
    assert prior_period_payment_due((2026, 4), date(2026, 5, 10)) == date(2026, 5, 20)
    assert prior_period_payment_due((2026, 1), date(2026, 8, 10)) == date(2026, 5, 25)
    # ст. 509 п. 7
    assert leasing_import_offset_base(160_000, 1_000_000, 100_000) == pytest.approx(144_000)


def test_a55_excess_written_off_reading_fork_r13():
    assert excess_written_off_on_deregistration(True, True, reading='A')
    assert not excess_written_off_on_deregistration(True, True, reading='B')
    assert excess_written_off_on_deregistration(False, False, reading='B')
