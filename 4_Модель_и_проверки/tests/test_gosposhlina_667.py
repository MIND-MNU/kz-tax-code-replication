from datetime import date
import pytest
from nk.fees.gosposhlina_667 import *

M = 4325.0


def test_plates():
    assert plate_fee('777') == 228 and plate_fee('777', True) == 285
    assert plate_fee('010') == 57 and plate_fee('010', True) == 114
    assert plate_fee('100') == 137 and plate_fee('999', True) == 194
    assert plate_fee('101') == 15 and plate_fee('989', True) == 72
    assert plate_fee('123') == 2.8 and plate_fee('123', chosen=True) == 10 and plate_fee('123', same_letters=True) == 57
    assert sum(len(v[0]) for v in PLATE_GROUPS.values()) == 118
    assert plate_fee('123', vehicle='moto') == 1.4 and plate_fee('x', transit=True) == 0.35
    assert plate_fee('x', duplicate_units=2) == 2.8 and plate_fee('x', duplicate_units=1) == 1.4
    assert plate_fee('777', state_body=True) == 2.8 and tractor_plate_fee() == 1


def test_real_estate():
    assert notary_real_estate_fee(30, relative=True) == 1 * M and notary_real_estate_fee(30) == 3 * M
    assert notary_real_estate_fee(30.01, relative=True) == 5 * M and notary_real_estate_fee(30.01) == 7 * M   # обрыв у порога 30 МРП
    assert notary_real_estate_fee(100, entity_party=True) == 10 * M
    assert notary_real_estate_fee(100, entity_party=True, mortgage_purchase=True) == 2 * M
    assert notary_real_estate_fee(100, entity_party=True, mortgage_purchase=True, mortgage_reading='B') == 10 * M
    assert notary_real_estate_fee(100, mortgage_purchase=True) == 2 * M
    assert notary_real_estate_fee(5, urban=False, entity_party=True) == 1 * M
    assert notary_real_estate_fee(500, urban=False, relative=True) == 0.5 * M and notary_real_estate_fee(500, urban=False) == 0.7 * M
    assert notary_vehicle_sale_fee(True) == 7 * M and notary_vehicle_sale_fee(relative=True) == 2 * M and notary_vehicle_sale_fee() == 5 * M


def test_notary():
    assert notary_fee('4') == 5 * M and notary_fee('17', True, 3) == pytest.approx(3 * 0.1 * M)
    assert notary_fee('16', False, 10) == pytest.approx(0.5 * M) and notary_fee('25', units=6) == pytest.approx(0.6 * M)
    assert notary_fee('22a') == 2 * M and notary_fee('22b') == 7 * M and notary_fee('12', True) == 0.5 * M
    with pytest.raises(ValueError):
        notary_fee('1')


def test_notary_exempt():
    assert notary_exempt(1, action='завещание') and not notary_exempt(1, action='договор')
    assert notary_exempt(3, inheritance_kind='b', lived_with_3y=True, still_lives=True)
    assert not notary_exempt(3, inheritance_kind='b', lived_with_3y=True, still_lives=False)
    assert notary_exempt(9, orphan=True, inheritance_certificate=True, age=17) and not notary_exempt(9, orphan=True, inheritance_certificate=True, age=18)
    assert notary_exempt(4, veteran_or_disabled=True) and not notary_exempt(5, kandas=True)


def test_other():
    assert other_action_fee('passport_36') == 8 * M and other_action_fee('apostille_per_document', units=3) == pytest.approx(1.5 * M)
    assert other_action_fee('weapon_registration_per_unit', units=2) == pytest.approx(0.2 * M)


def test_court_exempt():
    assert court_exempt(16, applies=True) and not court_exempt(16)
    assert not court_exempt(17, applies=True, protects_third_parties=True)
    assert court_exempt(18, applies=True, disabled_share=0.35) and not court_exempt(18, applies=True, disabled_share=0.34)
    assert court_exempt(32, today=date(2029, 12, 31), applies=True) and not court_exempt(32, today=date(2030, 1, 1), applies=True)
    assert not court_exempt(7, applies=True, related_to_case=False)


def test_669_671():
    assert citizenship_exempt('кандас') and not citizenship_exempt('кандас', used_before=True) and not citizenship_exempt('иное')
    assert visa_exempt('invitation', 'иностранные инвесторы') and visa_exempt('visa', 'иностранные инвесторы')
    assert not visa_exempt('visa', 'международный договор об отказе от консульских сборов') and visa_exempt('visa', 'x', error_by_officials=True)
    assert other_exempt('id_docs', PRIVILEGED_ID[2]) and not other_exempt('plate', PRIVILEGED_ID[2])
    assert other_exempt('plate', PRIVILEGED_ID[3]) and not other_exempt('plate', PRIVILEGED_ID[3], high_demand_plate=True)


def test_payment_and_consular():
    assert due_moment('court').startswith('до подачи') and cash_remittance_days(40_000) == 3 and cash_remittance_days(43_250) == 1
    assert consular_payer(True, False) and not consular_payer(False, False)
    assert consular_exempt('2') and not consular_exempt('14') and not consular_refund_allowed()
    assert consular_fee_tenge(50, 500) == 25_000 and consular_remit_deadline_day() == 10
    with pytest.raises(ValueError):
        consular_fee_tenge(None, 500)


def test_notary_fee_inheritance_certificates_units():
    assert notary_fee('7', units=3) == pytest.approx(3 * NOTARY_MRP['7'] * M) == pytest.approx(12_975) and notary_fee('7') == pytest.approx(4_325)


def test_court_exempt_pp18_reading():
    kw = dict(applies=True, disabled_share=0.2, own_interests=True)
    assert not court_exempt(18, **kw) and court_exempt(18, pp18_reading='A', is_association=True, **kw)
    assert not court_exempt(18, pp18_reading='A', is_association=False, **kw) and court_exempt(18, applies=True, disabled_share=0.35)
