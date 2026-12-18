from datetime import date
import pytest
from nk.nds.credit_methods import *


def test_doubtful_485():
    assert doubtful_reduction(160, 0.5) == 80
    assert doubtful_reduction(160, 0.5, based_on_480_7_1_or_2=True) == 0
    assert doubtful_adjustment_date(due_date=date(2026, 3, 9)) == date(2029, 3, 10)
    assert doubtful_adjustment_date(delivery_date=date(2026, 2, 28)) == date(2029, 2, 28)
    with pytest.raises(ValueError):
        doubtful_adjustment_date()
    assert payment_increase(80, 100, 400) == 20 and payment_increase(80, 500, 400) == 80
    assert write_off_reduction(160, 100) == 60
    assert credit_with_adjustment(100, decreases=150, increases=10) == -40         # ст. 486 п. 2


def test_methods_487_488():
    assert method_allowed('proportional') and method_allowed('separate')
    assert not method_allowed('proportional', builder_for_sale=True, for_construction_object=True)
    assert method_allowed('proportional', builder_for_sale=True, for_construction_object=False)
    with pytest.raises(ValueError):
        method_allowed('x')
    assert separate_for_turnover_allowed(3) and separate_for_turnover_allowed(1, year=2028) and not separate_for_turnover_allowed(2, year=2028)
    assert separate_for_turnover_allowed(7, year=2028) and not separate_for_turnover_allowed(7, year=2029)
    assert proportional_credit(160, 60, 100) == pytest.approx((96, 64))
    assert proportional_credit(160, 0, 0) == (160, 0)
    assert proportional_credit(-100, 50, 100) == (-50, -50)


def test_separate_489():
    a, n = separate_accounting_credit(100, 40, 200, 30, 100)
    assert a == pytest.approx(160) and n == pytest.approx(180)
    assert unfinished_construction_credit(500) == 500
    assert unfinished_construction_credit(500, part_of_mixed=True, vat_separately=1000, area_part=20, area_total=100) == 200
    rz, nz = residential_building_credit(1000, 200, 100, 400)
    assert rz == 200 and nz == 600


def test_additional_490():
    assert additional_credit_eligible('agri_producer') and additional_credit_eligible('processor_legal_entity')
    assert not additional_credit_eligible('agri_producer', excise_goods=True)
    assert not additional_credit_eligible('agri_cooperative', nonresident_pe_or_foreigner=True)
    assert additional_credit_eligible('processor_legal_entity', nonresident_pe_or_foreigner=True)
    assert not additional_credit_eligible('agri_producer', separate_accounting=False)
    assert additional_credit(1000, 600, 100) == pytest.approx(240)
    assert additional_credit(100, 600, 0) == 0


def test_processing_activities_490():
    assert processing_activity_eligible('meat') and not processing_activity_eligible('meat', catering=True)
    assert not processing_activity_eligible('chocolate_confectionery') and processing_activity_eligible('chocolate_confectionery', chocolate_agreement=True)
    with pytest.raises(ValueError):
        processing_activity_eligible('cars')


def test_a51_lessor_separate_turnover_and_490_split():
    from nk.nds.credit_methods import lessor_finance_lease_credit, proportional_credit, additional_credit_mixed_split
    assert lessor_finance_lease_credit(1000, True) == (1000, True)
    assert lessor_finance_lease_credit(1000, False) == (0.0, False)
    # без раздельных оборотов: 100 x 600/1000; раздельные 200 (облагаемые 200 из 200) вычитаются: 100 x 400/800
    assert proportional_credit(100, 600, 1000) == (60.0, 40.0)
    assert proportional_credit(100, 600, 1000, separate_taxable=200, separate_total=200) == (50.0, 50.0)
    assert additional_credit_mixed_split(100, 600, 1000) == (60.0, 40.0)
    assert additional_credit_mixed_split(1_000_000, 6_000_000, 10_000_000, other_taxable_turnover=3_000_000) == (600_000.0, 300_000.0)   # ст. 490 п. 2 ч. 3
