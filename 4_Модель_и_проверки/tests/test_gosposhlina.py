from datetime import date
import pytest
from nk.fees.gosposhlina import *


def test_basics():
    assert payer_of_fee(True) == 'обратившееся лицо' and payer_of_fee(True, True) == 'структурное подразделение'
    assert info_report_deadline(2026, 4) == date(2027, 1, 20) and info_report_deadline(2026, 1) == date(2026, 4, 20)
    assert rate_basis() == 'МРП на дату уплаты' and rate_basis(False) == 'процент от суммы иска'


def test_property_fee():
    assert property_claim_fee(1_000_000_000, 'entity') == 30_000_000
    assert property_claim_fee(10_000_000_000, 'entity') == 20_000 * 4325
    assert property_claim_fee(1_000_000, 'individual') == 10_000 and property_claim_fee(10**10, 'individual') == 10_000 * 4325
    assert tax_notice_claim_fee(100_000_000, 'ip_or_farm') == 100_000 and tax_notice_claim_fee(100_000_000, 'entity') == 1_000_000
    assert tax_notice_claim_fee(10**10, 'ip_or_farm') == 500 * 4325 and tax_notice_claim_fee(10**11, 'entity') == 20_000 * 4325


def test_court_fee_kinds():
    assert court_fee('divorce') == pytest.approx(0.3 * 4325) and court_fee('complaint_entity') == 5 * 4325 and court_fee('non_property') == 0.5 * 4325
    assert court_fee('court_order', 1_000_000, 'entity') == 15_000 and court_fee('enforcement_duplicate_or_foreign') == 5 * 4325
    assert court_fee('copies', documents=2, pages=10) == pytest.approx((0.2 + 0.3) * 4325)
    assert court_fee('moral_damage_individual', 1_000_000) == 10_000 and court_fee('defamation_losses_entity', 1_000_000) == 30_000
    assert court_fee('arbitration_annulment', base_fee=100_000) == 50_000
    assert court_fee('bankruptcy_entity') == 0.5 * 4325 and court_fee('solvency_restoration') == 0.3 * 4325
    assert court_fee('property', 1_000_000, 'entity') == 30_000 and court_fee('tax_notice', 1_000_000, 'ip_or_farm') == 1_000
    with pytest.raises(ValueError):
        court_fee('x')


def test_cassation_combined_visa():
    assert cassation_fee(100_000) == 50_000
    assert combined_claim_fee(10_000_000, 'entity') == pytest.approx(300_000 + 0.5 * 4325)
    assert visa_and_documents_fee('multi_entry_exit') == 30 * 4325 and visa_and_documents_fee('invitation_per_person', 3) == 1.5 * 4325
    assert visa_and_documents_fee('permanent_residence_permit') == 4 * 4325
    assert is_fee_object('court') and is_fee_object('apostille') and not is_fee_object('other')


def test_is_fee_object_exclusions():
    assert not is_fee_object('identity_documents', document='citizen_id', first_issue=True) and not is_fee_object('identity_documents', document='citizen_id', expired_replacement=True)
    assert not is_fee_object('identity_documents', document='refugee_card') and is_fee_object('identity_documents', document='citizen_id') and is_fee_object('identity_documents', document='residence')
    assert not is_fee_object('weapon_registration', weapon_kind='signal') and not is_fee_object('weapon_registration', weapon_kind='pneumatic', muzzle_energy_j=7.5, caliber_mm=4.5)
    assert is_fee_object('weapon_registration', weapon_kind='pneumatic', muzzle_energy_j=7.6, caliber_mm=4.5) and is_fee_object('weapon_registration', weapon_kind='civil')
    assert not is_fee_object('plates', plate_vehicle='car', plate_stored_within_term=True) and is_fee_object('plates', plate_vehicle='car') and is_fee_object('plates', plate_vehicle='truck', plate_stored_within_term=True)
