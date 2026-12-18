from datetime import date
import pytest
from nk.nds.credit import *


def test_credit_basic_480():
    assert credit_allowed_basic(160, True, True, 'invoice') == 160
    assert credit_allowed_basic(160, True, False, 'invoice') == 0           # не облагаемый оборот
    assert credit_allowed_basic(160, False, True, 'invoice') == 0           # не зарегистрирован
    assert credit_allowed_basic(160, True, True, 'invoice', supplier_payer_at_issue=False) == 0
    assert credit_allowed_basic(160, True, True, 'invoice', marked_in_e_system=False) == 0      # п. 8
    assert credit_allowed_basic(160, True, True, 'customs_declaration') == 160
    assert credit_allowed_basic(160, True, True, 'receipt') == 0


def test_credit_amounts_480():
    assert import_credit(100, 80) == 80 and import_credit(70, 80) == 70
    assert nonresident_services_credit(50, 40) == 40
    assert state_reserve_vat(116, 0.16, 100) == pytest.approx(16)
    assert state_reserve_vat(116, 0.16, 10) == 10
    assert credit_single_basis([date(2026, 5, 1), date(2026, 3, 1)]) == date(2026, 3, 1)
    assert liquidation_credit_reduction(-5) == 0 and liquidation_credit_reduction(7) == 7


def test_credit_period_481():
    assert credit_period_date('domestic', receipt=date(2026, 3, 5)) == date(2026, 3, 5)
    assert credit_period_date('import_non_eaeu', release=date(2026, 4, 2)) == date(2026, 4, 2)
    # ЕАЭС: платёж 10 апреля за период март: не ранее 20 апреля
    assert credit_period_date('import_eaeu', payment=date(2026, 4, 10), import_period_end=date(2026, 3, 31)) == date(2026, 4, 20)
    assert credit_period_date('import_eaeu', payment=date(2026, 5, 3), import_period_end=date(2026, 3, 31)) == date(2026, 5, 3)
    assert credit_period_date('import_eaeu', payment=date(2027, 1, 5), import_period_end=date(2026, 12, 31)) == date(2027, 1, 20)
    assert credit_period_date('registration', registration=date(2026, 6, 1)) == date(2026, 6, 1)
    with pytest.raises(ValueError):
        credit_period_date('x')


def test_not_credited_482():
    assert not_credited_reasons() == []
    assert not_credited_reasons(cash_payment=1000 * MRP) == []
    assert not_credited_reasons(cash_payment=1000 * MRP + 1) == ['2.3']
    assert not_credited_reasons(used_for_exempt_with_separate_accounting=True, no_digital_signature=True) == ['2.1', '2.2']
    assert not_credited_reasons(commission_agent_for_principal=True, forwarder_for_client=True) == ['3.1', '3.2']


def test_exclusion_and_adjustment_483_484():
    assert all(exclusion_applies(i) for i in (1, 2, 3, 4))
    with pytest.raises(ValueError):
        exclusion_applies(5)
    assert exclusion_period((2026, 3)) == (2026, 3)
    assert credit_adjustment_goods(1000, 0.16) == 160
    assert credit_adjustment_agri_zero(100) == 80
    assert credit_adjustment_land(160, 2, 10) == 32
    assert not spoilage_adjustment_applies(emergency_confirmed=True)
    assert spoilage_adjustment_applies(emergency_confirmed=True, documents_ok=False)
    assert spoilage_adjustment_applies()
    assert adjustment_applies_for_art_453(1) and adjustment_applies_for_art_453(6) and not adjustment_applies_for_art_453(3)
    assert adjusted_credit(100, decrease=150) == -50            # п. 8: отрицательное значение допустимо


def test_trip_rail_reduction_480_484():
    from nk.nds.credit import business_trip_credit, rail_free_passenger_credit, reduction_applies, adjustment_period
    assert business_trip_credit(16, True, True) == 16 and business_trip_credit(16, False, True) == 0 and business_trip_credit(16, True, False) == 0
    assert rail_free_passenger_credit(100, True) == 100 and rail_free_passenger_credit(100, False) == 0
    assert reduction_applies(1) and not reduction_applies(1, exempt_use_under_proportional_method=True)
    assert reduction_applies(2) and reduction_applies(7)
    with pytest.raises(ValueError):
        reduction_applies(8)
    assert adjustment_period(2, (2026, 2)) == (2026, 2)
    assert adjustment_period(6, (2026, 2), (2026, 3)) == (2026, 3)


def test_a50_exclusion_court_receipt_and_spoilage_norms():
    assert exclusion_applies(4) and not exclusion_applies(4, court_established_actual_receipt=True)
    assert exclusion_applies(1, court_established_actual_receipt=True)
    assert not spoilage_adjustment_applies(within_natural_loss_norm=True)
    assert not spoilage_adjustment_applies(martial_emergency_victim_doc=True)
    assert spoilage_adjustment_applies(martial_emergency_victim_doc=True, compensation_received=True)
    assert not spoilage_adjustment_applies(emergency_confirmed=True, compensation_received=True)


def test_a50b_media_and_register():
    from nk.nds.credit import credit_allowed_basic as c
    assert c(1200, True, True, 'media_invoice', media_vat_received_in_period=300) == 300
    assert c(1200, True, True, 'media_invoice') == 1200
    assert c(500, True, True, 'tax_register') == 500
    assert c(500, True, True, 'tax_register', register_confirmed=False) == 0
    assert c(500, True, True, 'tax_register', owned_at_registration=False) == 0
    assert c(500, True, True, 'tax_register', reorganization_new_entity=True) == 0


def test_special_issuer_fork_r14():
    from nk.nds.credit import credit_allowed_basic
    kw = dict(vat_in_document=160_000, buyer_registered_payer=True, used_for_taxable_turnover=True, document_kind=None)
    from nk.nds import credit as C
    kind = sorted(C.DOC_KINDS_6)[0]
    kw['document_kind'] = kind
    assert credit_allowed_basic(**kw, supplier_payer_at_issue=False, special_issuer=True, special_reading='A') == 160_000
    assert credit_allowed_basic(**kw, supplier_payer_at_issue=False, special_issuer=True, special_reading='B') == 0.0
    assert credit_allowed_basic(**kw, supplier_payer_at_issue=False, special_issuer=False, special_reading='A') == 0.0
