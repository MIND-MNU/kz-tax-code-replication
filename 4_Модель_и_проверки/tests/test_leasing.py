import pytest
from nk.admin.leasing import *


def test_212():
    assert is_financial_leasing(True) and is_financial_leasing(False, True) and not is_financial_leasing(False)
    assert lease_term_with_extension(36, True, 12) == 48 and lease_term_with_extension(36, False, 12) == 36
    assert subject_value(1000, 1500) == 1000 and subject_value(None, 1500) == 1500
    assert non_lease_rental_as_services(False, 700) == {'as_services': True, 'fee_for_services': 700}
    assert non_lease_rental_as_services(True, 700) == {'as_services': False, 'fee_for_services': 0.0}


def test_213_p2():
    assert meets_art213_p2(3, True) and not meets_art213_p2(2.9, True)
    assert meets_art213_p2(4, False, term_over_75pct_of_useful_life=True) and not meets_art213_p2(3, False, term_over_75pct_of_useful_life=True)
    assert meets_art213_p2(3, False, pv_payments_over_90pct=True) and not meets_art213_p2(3, False)
    assert term_over_75pct(4, 5) and not term_over_75pct(3.5, 5) and not term_over_75pct(3, 3)
    assert pv_over_90pct(91, 100) and not pv_over_90pct(90, 100)
    assert secondary_leasing_ok(True, True, True, True, True, 3) and not secondary_leasing_ok(True, True, True, True, True, 2.9) and not secondary_leasing_ok(False, True, True, True, True, 3)
    assert value_for_secondary(1000, 300) == 700 and value_for_secondary(100, 300) == 0


def test_213_p3():
    assert excluded_from_financial_leasing(terminated_before_3_years=True)
    assert not excluded_from_financial_leasing(terminated_before_3_years=True, termination_exception=True)
    assert not excluded_from_financial_leasing(terminated_before_3_years=True, secondary_leasing=True)
    assert excluded_from_financial_leasing(first_year_payments_share=0.51) and not excluded_from_financial_leasing(first_year_payments_share=0.5)
    assert excluded_from_financial_leasing(lessee_changed_before_3_years=True) and not excluded_from_financial_leasing(lessee_changed_before_3_years=True, lessee_reorganized=True)
    assert excluded_from_financial_leasing(lessor_changed=True) and not excluded_from_financial_leasing(lessor_changed=True, lessor_reorganized_by_conversion=True)
    assert excluded_from_financial_leasing(sublease=True)
    assert qualifies(3, True) and not qualifies(3, True, sublease=True) and not qualifies(3, True, first_year_payments_share=0.6)
    # Н2-4-42: платежи первого года 50% и 3 года договора: расторжение на 36-м месяце минус день
    assert not qualifies(3, True, terminated_before_3_years=True)


def test_exact_three_years():
    assert not meets_art213_p2(3, False, term_over_75pct_of_useful_life=term_over_75pct(3, 4))        # Н2-4-43
    assert meets_art213_p2(3.01, False, term_over_75pct_of_useful_life=term_over_75pct(3.01, 4))
