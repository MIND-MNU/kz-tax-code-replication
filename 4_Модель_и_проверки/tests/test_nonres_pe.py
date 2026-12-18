"""Тесты НК ст. 226-231: постоянное учреждение."""
from datetime import date
import pytest
from nk.nonres import pe


def test_226_basis_and_treaty():
    assert pe.pe_formed('fixed_place', place_kind='pipeline')
    assert not pe.pe_formed('fixed_place', place_kind='pipeline', treaty_definition=False)
    assert pe.pe_formed('dependent_agent', treaty_definition=True)
    assert not pe.pe_formed('joint_activity')
    assert pe.pe_formed('joint_activity', customer_in_kz=True)
    assert pe.pe_formed('staff_services', max_days_12m=184, one_project_or_related=True)
    with pytest.raises(ValueError):
        pe.pe_formed('x')


def test_226_exclusions():
    assert pe.preparatory_or_auxiliary(storage_display_only_without_sale=True)
    assert pe.preparatory_or_auxiliary(information_advertising_research_only=True)
    assert not pe.preparatory_or_auxiliary(storage_display_only_without_sale=True, part_of_main_activity=True)
    assert not pe.preparatory_or_auxiliary(storage_display_only_without_sale=True, for_nonresident_itself=False)
    assert not pe.preparatory_or_auxiliary()
    assert pe.staff_provision_no_pe(True, True, 110, 100) and pe.staff_provision_no_pe(True, True, 90, 100)
    assert not pe.staff_provision_no_pe(True, True, 111, 100) and not pe.staff_provision_no_pe(False, True, 100, 100) and not pe.staff_provision_no_pe(True, False, 100, 100)
    assert pe.registration_only_exclusion('bank_account') and pe.registration_only_exclusion('agent_property_purchase') and not pe.registration_only_exclusion('other')


def test_227():
    for k in pe.FIXED_PLACE_KINDS[:-2] + pe.FIXED_PLACE_KINDS[-1:]:
        if k != 'branch_not_representative_with_art226_activity':
            assert pe.fixed_place_pe(k)
    assert pe.fixed_place_pe('branch_not_representative_with_art226_activity')
    assert not pe.fixed_place_pe('branch_not_representative_with_art226_activity', is_representative_office_doing_art226_p2_pp1=True)
    assert not pe.fixed_place_pe('kiosk')
    assert pe.fixed_place_pe(exhibition_goods_sale_days=11) and not pe.fixed_place_pe(exhibition_goods_sale_days=10)


def test_228():
    assert pe.related_contracts(True) and pe.related_contracts(False, True) and pe.related_contracts(False, False, True) and not pe.related_contracts()
    assert pe.interrelated_contracts(True, 12) and not pe.interrelated_contracts(True, 12.1) and not pe.interrelated_contracts(False, 1)
    assert pe.interdependent_contracts(True) and not pe.interdependent_contracts(False)
    assert pe.similar_contracts(same_resources=True) and not pe.similar_contracts()
    # Р2-3-10: вариант Б: все признаки сразу
    assert not pe.similar_contracts(same_resources=True, reading='B')
    assert pe.similar_contracts(True, True, True, True, True, True, reading='B')
    stays = [(date(2026, 1, 1), date(2026, 4, 30)), (date(2026, 9, 1), date(2026, 11, 30))]
    assert pe.days_in_any_12_months(stays, date(2026, 1, 1), date(2026, 12, 31)) == 120 + 91
    assert pe.staff_services_pe(184, True) and not pe.staff_services_pe(183, True) and not pe.staff_services_pe(200, False)
    assert pe.staff_services_pe(pe.days_in_any_12_months(stays, date(2026, 1, 1), date(2026, 12, 31)), True)   # 211 > 183


def test_229():
    assert pe.dependent_agent(True) and not pe.dependent_agent(False)
    assert not pe.dependent_agent(True, only_preparatory=True)
    assert not pe.dependent_agent(True, customs_rep_or_broker=True) and pe.dependent_agent(True, customs_rep_or_broker=True, insurance_broker=True)
    assert pe.dependent_agent(False, stores_or_delivers_goods=True)
    assert pe.dependent_agent_pe(True) and not pe.dependent_agent_pe(False)
    assert pe.dependent_agent_pe(via_subsidiary=True, subsidiary_is_dependent_agent=True)
    assert not pe.dependent_agent_pe(via_subsidiary=True, subsidiary_is_dependent_agent=False)
    assert not pe.dependent_agent_pe(via_subsidiary=True, subsidiary_is_dependent_agent=True, only_equity_participation=True)


def test_231():
    assert pe.pe_start_date(date(2026, 3, 1)) == date(2026, 3, 1)
    assert pe.registrations_required(3) == 1 and pe.registrations_required(0) == 0
    assert pe.separate_pe_at_other_place(True, True) and not pe.separate_pe_at_other_place(False, True)
    assert pe.pe_after_deregistration(12, True) and not pe.pe_after_deregistration(13, True) and not pe.pe_after_deregistration(3, False)
    assert pe.branch_without_pe_treated_as_pe(True) == {'pe_rules_apply': True, 'treaty_refund_art699_701': True}
    assert pe.branch_without_pe_treated_as_pe(False)['pe_rules_apply'] is False


def test_226_p2_exclusions_apply_to_all_bases():
    assert pe.pe_formed('fixed_place', place_kind='management_office_mine_field')
    assert not pe.pe_formed('fixed_place', place_kind='management_office_mine_field', preparatory_only=True)
    assert not pe.pe_formed('staff_services', max_days_12m=184, one_project_or_related=True, staff_provision_exclusion=True)
    assert not pe.pe_formed('fixed_place', place_kind='pipeline', registration_purpose='bank_account')
    assert pe.pe_formed('fixed_place', place_kind='pipeline', registration_purpose='other')
    assert pe.pe_formed('fixed_place', place_kind='pipeline', preparatory_only=True, treaty_definition=True)


def test_226_p2_staff_services_deemed_abroad():
    from nk.nonres.source_income import staff_provision_services_income
    assert staff_provision_services_income('консультационные', True)
    assert not staff_provision_services_income('консультационные', False)
    assert not staff_provision_services_income('строительные', True)


def test_229_p2_reading_R27():
    a = pe.dependent_agent(True, only_preparatory=True)
    b = pe.dependent_agent(True, only_preparatory=True, reading='B')
    assert not a and b
    assert pe.dependent_agent(True) and pe.dependent_agent(True, reading='B')
    with pytest.raises(ValueError):
        pe.dependent_agent(True, reading='C')


def test_a125_preparatory_only_all_readings():
    for r in ('A', 'B'):
        assert not pe.pe_formed('dependent_agent', preparatory_only=True, is_dependent_agent=pe.dependent_agent(True, only_preparatory=False, reading=r))
    assert pe.dependent_agent(True, only_preparatory=True, reading='B') and not pe.dependent_agent(True, only_preparatory=True, reading='A')
