from nk.admin.info import notary_reports_contract, bank_reports_debtor_accounts


def test_notary_threshold():
    assert not notary_reports_contract(4_325_000, False) and notary_reports_contract(4_325_001, False) and notary_reports_contract(1, True)


def test_bank_debtor_threshold():
    assert not bank_reports_debtor_accounts(10_812_500, 3) and bank_reports_debtor_accounts(10_812_501, 3) and not bank_reports_debtor_accounts(20_000_000, 1.9)


def test_submission_and_delivery_dates():
    from datetime import date
    from nk.admin.documents import submission_allowed, submission_date, delivery_date
    assert not submission_allowed('registered_mail', is_vat_return=True) and not submission_allowed('state_corporation', is_vat_return=True) and submission_allowed('in_person', True)
    assert submission_date('registered_mail', registered=date(2026, 3, 1), mail_mark=date(2026, 3, 30)) == date(2026, 3, 30)
    assert submission_date('electronic_portal', sent_via_portal=date(2026, 3, 31)) == date(2026, 3, 31)
    assert delivery_date('registered_mail', mail_receipt_mark=date(2026, 5, 10)) == date(2026, 5, 10)
    assert delivery_date('registered_mail', returned_mail=True, inspection_date=date(2026, 6, 1), return_date=date(2026, 5, 20)) == date(2026, 6, 1)
    assert delivery_date('registered_mail', returned_mail=True, inspection_date=date(2026, 6, 1), return_date=date(2026, 5, 20), notice_of_audit_result=True) == date(2026, 5, 20)
    assert delivery_date('electronic', electronic_delivered=date(2026, 5, 2)) == date(2026, 5, 2)


def test_obligation_rules_art62_65_85():
    from datetime import date, timedelta
    from nk.admin.obligation import (payment_day, repayment_order, deadline_end, limitation_years, limitation_extension_years, limitation_expiry,
                                     limitation_suspension_days, penalty_accrues, penalty_amount)
    assert payment_day('bank_order', received_by_bank=date(2026, 4, 9)) == date(2026, 4, 9)
    assert payment_day('cash', deposited=date(2026, 4, 10)) == date(2026, 4, 10)
    assert payment_day('bank_order', received_by_bank=date(2026, 4, 9), withheld_by_agent=True, withheld=date(2026, 4, 1)) == date(2026, 4, 1)
    assert repayment_order(150, 100, 30, 50) == {'arrears': 100, 'penalties': 30, 'fines': 20, 'rest': 0}
    wk = lambda d: d.weekday() < 5
    assert deadline_end(date(2026, 8, 15), wk) == date(2026, 8, 17)      # суббота -> понедельник
    assert limitation_years(large_entrepreneur=True) == 5 and limitation_years() == 3
    assert limitation_extension_years(additional_report_last_year=True) == 1 and limitation_extension_years(kpn_loss_transfer_report_last_year=True) == 3
    assert limitation_expiry(date(2026, 12, 31), 3, extension_years=1, suspended_days=10) == date(2031, 1, 10)
    assert limitation_suspension_days(date(2026, 1, 10), date(2026, 3, 1)) == 50
    assert limitation_suspension_days(date(2026, 1, 10), date(2026, 3, 1), completed_after_expiry=True, days_left_at_start=20) == 0
    assert not penalty_accrues({'emergency'}) and penalty_accrues(())
    assert abs(penalty_amount(1_000_000, [0.155] * 30) - 15_925.34) < 1
    assert abs(penalty_amount(1_000_000, [0.155] * 30, horizontal_monitoring=True) - 8_280.82) < 1


def test_trust_and_succession_art66_73():
    from nk.admin.trust import (trust_obligor, trust_net_income, founder_deducts_reward, trust_transfer_is_sale, manager_individual_options, manager_legal_options,
                                heir_debt, debt_written_off, missing_person_obligation)
    # было: trust_obligor('shares', other_cases=True) == 'manager'; по норме выгодоприобретатель в иных случаях по акциям исполняет сам (НК ст. 66 п. 1 пп. 1))
    assert trust_obligor('shares') == 'founder' and trust_obligor('shares', other_cases=True) == 'founder' and trust_obligor('other') == 'manager'
    assert trust_net_income(1000, 400) == 600 and trust_net_income(100, 400) == 0
    assert not founder_deducts_reward(True) and founder_deducts_reward(False)
    assert not trust_transfer_is_sale()
    assert not manager_individual_options('legal')['apply_art400'] and manager_individual_options('nonresident_individual')['rate_art682']
    assert manager_legal_options()['rate_art357_p1']
    assert heir_debt(900_000, 500_000) == 500_000 and heir_debt(900_000, 2_000_000) == 900_000 and heir_debt(900_000, 500_000, True) == 0
    assert debt_written_off(900_000, 500_000) == 400_000
    assert missing_person_obligation(False) == 'suspended' and missing_person_obligation(True) == 'guardian'


def test_closure_deadlines_art74_78():
    from datetime import date
    from nk.admin.closure import (add_workdays, closure_report_deadline, additional_report_payment_deadline, closure_conditions_met, founders_residual_debt,
                                  overpayment_offset_and_refund)
    wk = lambda d: d.weekday() < 5
    assert add_workdays(date(2026, 3, 5), 3, wk) == date(2026, 3, 10)           # чт -> пн, вт, ... (пт, пн, вт)
    assert closure_report_deadline('liquidation', date(2026, 3, 5), wk) == date(2026, 3, 10)
    assert closure_report_deadline('entrepreneur', date(2026, 3, 1), wk) == date(2026, 3, 31)
    assert closure_report_deadline('pe_transfer', date(2026, 3, 1), wk) == date(2026, 3, 16)
    assert additional_report_payment_deadline(date(2026, 3, 1)) == date(2026, 3, 11)
    assert closure_conditions_met() and not closure_conditions_met(tax_debt=1) and not closure_conditions_met(overpaid=5)
    assert founders_residual_debt(1000, 400, True) == 600 and founders_residual_debt(1000, 400) == 0
    assert overpayment_offset_and_refund(300, 200) == (200, 100)


def test_trust_income_art70_71():
    from nk.admin.trust import founder_trust_income, manager_trust_income
    assert founder_trust_income(1000, 150) == 850 and founder_trust_income(100, 150) == 0
    assert manager_trust_income(50, 150) == 200


def test_measures_art80_89():
    from datetime import date
    from nk.admin.measures import (execution_deadline, issue_deadline, debt_limit, expense_suspension_applies, property_restriction_amount, securing_suspended)
    wk = lambda d: d.weekday() < 5
    assert execution_deadline(date(2026, 3, 2), 'debt_repayment', wk) == date(2026, 3, 16)
    assert execution_deadline(date(2026, 3, 2), 'individual_debt_repayment', wk) == date(2026, 4, 13)  # Р-35, чтение А
    assert execution_deadline(date(2026, 3, 2), 'individual_debt_repayment', wk, reading='B') == date(2026, 3, 16)  # Р-35, чтение Б
    assert execution_deadline(date(2026, 3, 2), 'vat_simplified_refund', wk) is None
    assert execution_deadline(date(2026, 3, 2), 'info_default', wk) == date(2026, 4, 13)
    assert issue_deadline(date(2026, 3, 2), 'location_confirmation', wk) == date(2026, 3, 3)
    assert debt_limit(10_000) == 86_500 and debt_limit(500_000) == 500_000
    assert expense_suspension_applies(100, 50) and not expense_suspension_applies(10, 50) and expense_suspension_applies(10, 50, other_grounds={'uvedomlenie'})
    assert not expense_suspension_applies(10, 50, account=False, other_grounds={'x'})
    # было: предельный размер 500 тг; по норме не менее 20 МРП = 86 500 (НК ст. 5 пп. 4)), числа подняты на тот же порядок
    assert property_restriction_amount(100_000, 86_500) == 100_000 and property_restriction_amount(10_000, 86_500, appealed_amount=30_000, appealed=True) == 30_000
    assert property_restriction_amount(10_000, 86_500, appealed_amount=30_000, appealed=True, horizontal_monitoring=True) == 0
    assert securing_suspended('court') and securing_suspended('authority') and not securing_suspended('authority', 16, True) and securing_suspended('authority', 15, True)


def test_emergency_art91_and_razvilka_r2_1_2():
    from datetime import date
    from nk.admin.obligation import penalty_accrues, emergency_suspension_end
    assert penalty_accrues({'emergency_unaffected'}) and not penalty_accrues({'emergency_unaffected'}, reading='B')
    assert not penalty_accrues({'emergency'})
    assert emergency_suspension_end(date(2026, 3, 31), True) == date(2026, 3, 31)
    assert emergency_suspension_end(date(2026, 1, 31), False) == date(2026, 2, 28)
    assert emergency_suspension_end(date(2026, 12, 15), False, months_after=3) == date(2027, 1, 15)


def test_cash_register_art110():
    from nk.admin.kkm import cash_register_required, kkm_function
    assert cash_register_required('entrepreneur') and not cash_register_required('individual') and not cash_register_required('second_tier_bank')
    assert not cash_register_required('national_post') and cash_register_required('national_post', national_post_no_telecom_place=True)
    assert cash_register_required('individual', vending_or_terminal=True) and not cash_register_required('entrepreneur', cash_settlements=False)
    assert kkm_function(True) == 'without_data_transfer' and kkm_function(False) == 'with_data_transfer'


def test_registration_art94_109():
    from datetime import date
    from nk.admin.registration import (turnover_threshold, vat_registration_deadline, registration_deadline, is_dormant, excise_nonfiling_deregistration,
                                       forced_closure_debt_condition)
    wk = lambda d: d.weekday() < 5
    assert turnover_threshold() == 43_250_000
    assert vat_registration_deadline(date(2026, 3, 5), wk) == date(2026, 3, 12)
    assert registration_deadline('nonresident_pe', date(2026, 3, 1)) == date(2026, 3, 31)
    assert registration_deadline('foreign_company_letter', date(2026, 1, 31)) == date(2026, 3, 2) and registration_deadline('foreign_company_letter', date(2026, 12, 10)) == date(2027, 1, 11)
    assert registration_deadline('ip_change', date(2026, 3, 5), wk) == date(2026, 3, 19)
    assert registration_deadline('activity_notice', date(2026, 3, 10), wk) == date(2026, 3, 5)
    assert is_dormant(12) and not is_dormant(11) and excise_nonfiling_deregistration(3) and not excise_nonfiling_deregistration(2)
    assert forced_closure_debt_condition(25_950) and not forced_closure_debt_condition(25_951)


def test_deferral_art115_117_132_133():
    from nk.admin.deferral import (max_term_months, penalties_accrue_during_change, deferral_terminated, horizontal_refusal, automatic_zero_report_formed,
                                   suspension_within_limitation)
    assert max_term_months('deferral') == 6 and max_term_months('installment') == 36 and max_term_months('deferral', True) == 12 and max_term_months('installment', True) == 12
    assert penalties_accrue_during_change() and not penalties_accrue_during_change(restructuring=True) and not penalties_accrue_during_change(vat_import_producer_deferral_up_to_year=True)
    assert not penalties_accrue_during_change(emergency_zone_or_affected=True) and penalties_accrue_during_change(emergency_zone_or_affected=True, emergency_exception_applies=False)
    assert deferral_terminated(6) and not deferral_terminated(5) and deferral_terminated(0, paid_all_early=True)
    assert horizontal_refusal(True) and not horizontal_refusal(False)
    assert automatic_zero_report_formed(True, False) and not automatic_zero_report_formed(True, True)
    assert suspension_within_limitation(1000, 1095) and not suspension_within_limitation(1096, 1095)


def test_vat_refund_art122_131():
    from datetime import date
    from nk.admin.vat_refund import (constant_zero_rate_sales, refundable_excess, simplified_refund_allowed, refund_deadline, investment_refund_schedule,
                                     overpayment_claim_last_year)
    wk = lambda d: d.weekday() < 5
    assert constant_zero_rate_sales([0.8, 0.7, 0.95]) and not constant_zero_rate_sales([0.8, 0.69, 0.95]) and not constant_zero_rate_sales([0.9, 0.9])
    assert refundable_excess(100, 60, True) == 100 and refundable_excess(100, 60, False) == 60
    assert refundable_excess(100, 60, False, intl_transport_volume_share=0.4, credit_period=120) == 48
    assert simplified_refund_allowed(False, 0.5, False, True) and not simplified_refund_allowed(False, 0.49, False, True) and not simplified_refund_allowed(True, 0.1, True, True)
    assert refund_deadline('simplified', date(2026, 3, 2), wk) == date(2026, 3, 23) and refund_deadline('conclusion', date(2026, 3, 2), wk) == date(2026, 3, 16)
    assert sum(investment_refund_schedule(2000)) == 2000 and len(investment_refund_schedule(2000)) == 20
    assert overpayment_claim_last_year(2026, 3) == 2029


def test_overpayment_art120_121():
    from nk.admin.vat_refund import overpaid_amount, offset_or_refund_allowed, state_duty_refund_share
    assert overpaid_amount(1000, 800) == 200 and overpaid_amount(1000, 800, offset_to_other=150, refunded=30) == 20 and overpaid_amount(500, 800) == 0
    assert not offset_or_refund_allowed('state_duty') and offset_or_refund_allowed('state_duty', within_art_120_p3_p4_exception=True, operation='refund') and not offset_or_refund_allowed('state_duty', within_art_120_p3_p4_exception=True) and not offset_or_refund_allowed('consular_fee')
    assert not offset_or_refund_allowed('tax', suspended_reporting_or_audit=True) and not offset_or_refund_allowed('tax', years_since_payment=4, limitation_years=3)
    assert not offset_or_refund_allowed('tax', other_taxpayer_debt=True) and offset_or_refund_allowed('tax', other_taxpayer_debt=True, structural_unit_pair=True)
    assert state_duty_refund_share('cassation') == 0.5


def test_excess_vat_art124_125():
    from nk.admin.vat_refund import (excess_refund_categories, excess_after_exclusions, refund_cap, late_refund_penalty, unconfirmed_refund_repayment, excess_in_kind_volume)
    assert excess_refund_categories(zero_rate_sales=True) and not excess_refund_categories()
    assert excess_after_exclusions(100, 30, 20, 10) == 40 and excess_after_exclusions(100, 90, 20) == 0
    assert refund_cap(100, 80) == 80
    assert late_refund_penalty(1_000_000, [0.155] * 30, insufficient_treasury_funds=True) == 0
    assert abs(late_refund_penalty(1_000_000, [0.155] * 30) - 15_924.66) < 1
    assert unconfirmed_refund_repayment(1_000_000, [0.155] * 30, 0) > 1_015_000
    assert excess_in_kind_volume(120, 100) == 20 and excess_in_kind_volume(90, 100) == 0


def test_vat_refund_special_art129_131():
    from nk.admin.vat_refund import refundable_credit_part_129, grant_vat_refund_conditions, diplomatic_vat_refund_allowed
    assert refundable_credit_part_129(30, 20) == 50 and refundable_credit_part_129(30, 20, excess=40) == 40
    assert grant_vat_refund_conditions(True, True, True) and not grant_vat_refund_conditions(True, False, True)
    assert diplomatic_vat_refund_allowed(34_600) and not diplomatic_vat_refund_allowed(34_599) and diplomatic_vat_refund_allowed(100, utilities=True) and diplomatic_vat_refund_allowed(1e9, mission_restricted=True)


def test_esf_control_art137_140():
    from nk.admin.esf_control import vat_balance, esf_gets_registration_number, unused_funds_to_return, camerals_notice_executed
    b = vat_balance(1000, 200, 50, 30, 700, 80)
    assert b == 500 and esf_gets_registration_number(500, b) and not esf_gets_registration_number(501, b) and esf_gets_registration_number(520, b, top_up=20)
    assert unused_funds_to_return(100, 30) == 70 and unused_funds_to_return(10, 30) == 0
    assert camerals_notice_executed(True, filed_report_by_notice=True) and camerals_notice_executed(False, explanation_filed=True) and not camerals_notice_executed(True)


def test_monitoring_art144_149():
    from datetime import date
    from nk.admin.monitoring import (large_taxpayer_monitoring_member, list_period, monitoring_deadline, horizontal_start_year, horizontal_agreement_valid, horizontal_check_deadline)
    wk = lambda d: d.weekday() < 5
    m = 4325.0
    assert large_taxpayer_monitoring_member([2e6 * m] * 3, m) and not large_taxpayer_monitoring_member([2e6 * m, 1.9e6 * m, 2e6 * m], m)
    assert large_taxpayer_monitoring_member([0, 0, 0], m, bank_or_insurer=True, gross_income=3e6 * m + 1) and not large_taxpayer_monitoring_member([0, 0, 0], m, bank_or_insurer=True, gross_income=3e6 * m)
    assert large_taxpayer_monitoring_member([0, 0, 0], m, fixed_assets_balance=325_000 * m, income_rank=300) and not large_taxpayer_monitoring_member([0, 0, 0], m, fixed_assets_balance=325_000 * m, income_rank=301)
    assert not large_taxpayer_monitoring_member([9e9] * 3, m, in_liquidation_on_oct_1=True)
    assert list_period(2026) == (2027, 2028) and horizontal_start_year(2026) == 2027 and horizontal_agreement_valid(3) and not horizontal_agreement_valid(2.9)
    assert horizontal_check_deadline(2026) == date(2028, 6, 30)
    assert monitoring_deadline('lt_requirement', date(2026, 3, 2), wk) == date(2026, 3, 23)


def test_appeal_and_collection_art189_196():
    from datetime import date
    from nk.admin.appeal import (individual_debt_collection_applies, travel_ban_applies, tax_order_deadline, appeal_filing_deadline, appeal_review_deadline)
    wk = lambda d: d.weekday() < 5
    assert individual_debt_collection_applies(4_326) and not individual_debt_collection_applies(4_325)
    assert travel_ban_applies(100, 50, 3.1) and not travel_ban_applies(100, 50, 3) and not travel_ban_applies(10, 50, 6)
    assert not travel_ban_applies(100, 50, 6, as_of=date(2026, 6, 30))
    assert tax_order_deadline(date(2026, 3, 2), wk) == date(2026, 3, 9)
    assert appeal_filing_deadline(date(2026, 3, 2), wk) == date(2026, 4, 13)
    assert appeal_review_deadline(date(2026, 3, 2), False, wk) == date(2026, 4, 13) and appeal_review_deadline(date(2026, 3, 2), True, wk) > date(2026, 4, 13)


def test_collection_order_art186_188():
    from nk.admin.appeal import debtor_collection_amount, property_collection_allowed
    assert debtor_collection_amount(100, 60) == 60 and debtor_collection_amount(100, 160) == 100
    assert property_collection_allowed(True, True) and not property_collection_allowed(True, False)


def test_appeal_suspension_and_refusal_art191_194():
    from nk.admin.appeal import arrears_excluding_appealed, appeal_refused
    assert arrears_excluding_appealed(1000, 400, True) == 600 and arrears_excluding_appealed(1000, 400, False) == 1000
    assert appeal_refused(late=True) and appeal_refused(lawsuit_filed=True) and not appeal_refused()


def test_audit_terms_art163_173():
    from datetime import date
    from nk.admin.audit_terms import (audit_max_workdays, audit_calendar_limit_ok, suspension_excluded_from_audit_term, indirect_method_applies_to_individual,
                                      documents_request_deadline)
    assert audit_max_workdays('single_location', extended_by='none') == 30 and audit_max_workdays('single_location') == 40 and audit_max_workdays('single_location', extended_by='higher') == 50
    assert audit_max_workdays('multi_location') == 65 and audit_max_workdays('multi_location', extended_by='higher') == 160 and audit_max_workdays('monitored', extended_by='higher') == 180
    # было: продление налоговым органом проверки уполномоченного органа давало 160; по норме продлевает только уполномоченный орган (ст. 163 п. 3 пп. 2))
    assert audit_max_workdays('multi_location', appointed_by='authorized', extended_by='authorized') == 160
    assert audit_max_workdays('multi_location', appointed_by='authorized') == 30
    assert audit_calendar_limit_ok('multi_location', 180) and not audit_calendar_limit_ok('multi_location', 181) and audit_calendar_limit_ok('multi_location', 300, large_entrepreneur=True)
    assert suspension_excluded_from_audit_term(topic='transfer_pricing') and not suspension_excluded_from_audit_term()
    assert indirect_method_applies_to_individual(1_000_000, 5_000_000) and not indirect_method_applies_to_individual(5_000_000, 1_000_000)
    assert documents_request_deadline(date(2026, 3, 2)) == date(2026, 4, 13)


def test_ip_accounting_art220():
    from nk.admin.ip_accounting import fx_to_tenge, inventory_unit_cost_total, weighted_average_unit_cost
    assert fx_to_tenge(100, 480.5) == 48_050
    assert inventory_unit_cost_total(1000, 100, 50, 30, 20, -40, 10, 5) == 1175
    assert weighted_average_unit_cost(10, 1000, [(10, 1400)]) == 120 and weighted_average_unit_cost(0, 0, []) == 0


def test_excise_marking_art175():
    from nk.admin.excise_control import marking_required
    assert marking_required('alcohol') == 'control_stamps' and marking_required('tobacco') == 'identification_means'
    assert marking_required('alcohol', bulk_wine_or_beer=True) is None and marking_required('alcohol', exported=True) is None and marking_required('tobacco', transit=True) is None
    assert marking_required('alcohol', individual_age=21, individual_liters=3) is None and marking_required('alcohol', individual_age=20, individual_liters=1) == 'control_stamps'
    assert marking_required('alcohol', individual_age=30, individual_liters=3.5) == 'control_stamps'


def test_documents_requirement_art164():
    from datetime import date
    from nk.admin.audit_terms import documents_requirement_deadline
    assert documents_requirement_deadline(date(2026, 3, 2)) == date(2026, 3, 16)


def test_appeal_restoration():
    from datetime import date
    from nk.admin.appeal import (appeal_review_deadline, suspension_end_thematic, appeal_filing_date, appeal_in_time, appeal_deadline_restoration)
    wk = lambda d: d.weekday() < 5
    base = appeal_review_deadline(date(2026, 3, 2), False, wk)
    assert base == date(2026, 4, 13)
    assert appeal_review_deadline(date(2026, 3, 2), False, wk, additions=2) == appeal_review_deadline(date(2026, 3, 2), False, wk, extension_days=30)
    assert appeal_review_deadline(date(2026, 3, 2), False, wk, study_extension_days=200) == appeal_review_deadline(date(2026, 3, 2), False, wk, extension_days=90)
    # приостановление: было пять рабочих дней (с 09.03 по 13.03 включительно), по норме «с даты ... до даты» день окончания 13.03
    # не входит: четыре рабочих дня 09.03-12.03 (НК ст. 196 п. 1 пп. 2))
    assert appeal_review_deadline(date(2026, 3, 2), False, wk, suspensions=((date(2026, 3, 8), date(2026, 3, 13)),)) == appeal_review_deadline(date(2026, 3, 2), False, wk, extension_days=4)
    assert suspension_end_thematic(date(2026, 3, 2), wk) == date(2026, 3, 23)
    assert appeal_filing_date('post', postmark=date(2026, 4, 10)) == date(2026, 4, 10)
    assert appeal_in_time('post', date(2026, 3, 2), wk, postmark=date(2026, 4, 13)) and not appeal_in_time('in_person', date(2026, 3, 2), wk, registered=date(2026, 4, 14))
    # восстановление срока: только нетрудоспособность, 10 рабочих дней
    assert appeal_deadline_restoration('temporary_incapacity', date(2026, 5, 4), date(2026, 5, 18), date(2026, 5, 18), wk)
    assert not appeal_deadline_restoration('temporary_incapacity', date(2026, 5, 4), date(2026, 5, 19), date(2026, 5, 18), wk)
    assert not appeal_deadline_restoration('business_trip', date(2026, 5, 4), date(2026, 5, 5), date(2026, 5, 5), wk)


def test_collection_thresholds():
    from nk.admin.appeal import bank_account_collection_applies, debtor_collection_applies
    assert bank_account_collection_applies(100_000, 86_500) and not bank_account_collection_applies(86_500, 86_500)
    assert debtor_collection_applies(100_000, 86_500, True) and not debtor_collection_applies(100_000, 86_500, False)
    assert not debtor_collection_applies(50_000, 86_500, True)


def test_marking_tobacco_individual_and_collateral():
    from datetime import date
    from nk.admin.excise_control import marking_required, collateral_to_budget_date, collateral_return_deadline
    wk = lambda d: d.weekday() < 5
    assert marking_required('tobacco', individual_age=18, tobacco_kind='cigarettes', tobacco_qty=200) is None
    assert marking_required('tobacco', individual_age=18, tobacco_kind='cigarettes', tobacco_qty=201) == 'identification_means'
    assert marking_required('tobacco', individual_age=17, tobacco_kind='cigars', tobacco_qty=10) == 'identification_means'
    assert marking_required('tobacco', individual_age=30, tobacco_kind='assortment_grams', tobacco_qty=250) is None
    assert marking_required('alcohol', individual_age=18, individual_liters=1) == 'control_stamps'
    assert collateral_to_budget_date(date(2026, 3, 2), wk) == date(2026, 3, 9) and collateral_to_budget_date(date(2026, 3, 2), wk, emergency=True) is None
    assert collateral_return_deadline(date(2026, 3, 2), wk) == date(2026, 3, 16)


def test_monitoring_horizontal_extension_and_list():
    from datetime import date
    from nk.admin.monitoring import horizontal_check_deadline, list_status_after_event
    assert horizontal_check_deadline(2026) == date(2028, 6, 30)
    assert horizontal_check_deadline(2026, date(2028, 5, 1)) == date(2028, 9, 28)
    assert horizontal_check_deadline(2026, date(2028, 3, 1)) == date(2028, 6, 30)
    assert horizontal_check_deadline(2026, date(2028, 5, 1), 200) == date(2028, 9, 28)
    assert list_status_after_event('reorganization') == 'successor_remains' and list_status_after_event('liquidation', True) == 'excluded'
    assert list_status_after_event('criteria_lost', True) == 'remains' and list_status_after_event('criteria_lost') == 'excluded'


def test_camerals_notice_wide():
    from nk.admin.esf_control import camerals_notice_executed, explanation_allowed
    assert camerals_notice_executed(True, self_employed_reflected_or_paid=True) and camerals_notice_executed(True, regime_transition_actions=True)
    assert camerals_notice_executed(True, partial_eliminated=True, partial_explanation_for_rest=True) and not camerals_notice_executed(True, partial_eliminated=True)
    assert not camerals_notice_executed(False, explanation_filed=True, ground='invalid_transaction')
    assert camerals_notice_executed(False, explanation_filed=True, ground='invalid_transaction', court_established_actual_acquisition=True)
    assert explanation_allowed(None) and not explanation_allowed('invalid_registration')


def test_deferral_terminated_court_act():
    from nk.admin.deferral import deferral_terminated
    assert deferral_terminated(0, court_act=True) and not deferral_terminated(0) and not deferral_terminated(5) and deferral_terminated(6)


def test_refund_schedule_and_diplomatic_cap():
    from datetime import date
    from nk.admin.vat_refund import refund_schedule_kind, big_project_refund_deadline, diplomatic_vat_refund_amount
    assert refund_schedule_kind('subsoil_export') == 'installments_20' and refund_schedule_kind('construction', 648_750_000_000.0) == 'installments_20'
    assert refund_schedule_kind('construction', 648_750_000_001.0) == 'lump_55_workdays'
    assert big_project_refund_deadline(date(2026, 3, 2), lambda d: d.weekday() < 5) == date(2026, 5, 18)
    assert diplomatic_vat_refund_amount(10_000, 80_000) == 10_000 and diplomatic_vat_refund_amount(10_000, 80_000, restriction_cap=4_000) == 4_000
    assert diplomatic_vat_refund_amount(10_000, 30_000) == 0.0


def test_vat_refund_categories_common_minerals_and_in_kind_offset():
    from nk.admin.vat_refund import excess_refund_categories, excess_in_kind_volume
    assert excess_refund_categories(subsoil_contract=True) and not excess_refund_categories(subsoil_contract=True, subsoil_contract_kind='common_minerals')
    assert excess_refund_categories(subsoil_contract=True, subsoil_contract_kind='common_minerals', zero_rate_sales=True)
    assert excess_in_kind_volume(120, 100, 5) == {'excess': 20, 'offset': 5, 'excess_left': 15, 'obligation_left': 0}
    assert excess_in_kind_volume(120, 100, 50)['offset'] == 20 and excess_in_kind_volume(120, 100, 50)['obligation_left'] == 30


def test_auto_offset_and_state_fee_date():
    from datetime import date
    from nk.admin.vat_refund import state_fee_refund_deadline, auto_offset, refund_after_offset
    assert state_fee_refund_deadline(date(2026, 3, 10)) == date(2029, 3, 12)   # было 10.03.2029 (суббота) без переноса; с I10 перенос (закон «О правовых актах» ст. 14 п. 3 ч. 2)
    assert state_fee_refund_deadline(date(2026, 3, 10), reading_64='A') == date(2029, 3, 10) and state_fee_refund_deadline(date(2028, 2, 29)) == date(2031, 2, 28)
    r = auto_offset(100, {'current_same_type_due': 30, 'arrears_same_type': 20, 'arrears_other_types': 25, 'penalties': 15, 'fines': 10})
    assert r['current_same_type_due'] == 30 and r['arrears_other_types'] == 25 and r['penalties'] == 15 and r['fines'] == 10 and r['remainder'] == 0
    r2 = auto_offset(60, {'current_same_type_due': 30, 'arrears_same_type': 20, 'arrears_other_types': 25})
    assert r2['arrears_other_types'] == 10 and r2['remainder'] == 0
    assert refund_after_offset(100, 40) == {'offset': 40, 'refund': 60} and refund_after_offset(100, 0)['refund'] == 100


def test_offset_refund_art121_extended():
    from nk.admin.vat_refund import offset_or_refund_allowed as f
    assert not f('state_duty', operation='refund', within_art_120_p3_p4_exception=True, state_duty_reason='claim_withdrawn')
    assert f('state_duty', operation='refund', within_art_120_p3_p4_exception=True, state_duty_reason='court_settlement')
    assert not f('property_tax', suspended_reporting_or_audit=True) and not f('vat_tax', suspended_reporting_or_audit=True) and not f('water_fee', suspended_reporting_or_audit=True)
    # было f('fine', suspended_reporting_or_audit=True) с зачётом по умолчанию; по норме штраф не засчитывается (НК ст. 122 п. 1, ст. 120 п. 4), проверяется возврат (пачка p04)
    assert f('fine', suspended_reporting_or_audit=True, operation='refund')
    assert not f('vat_tax', vat_excess_against_deferred_vat=True) and f('vat_tax', operation='refund', vat_excess_against_deferred_vat=True)
    assert not f('vat_tax', operation='refund', foreign_internet_company_vat=True) and f('vat_tax', operation='offset', foreign_internet_company_vat=True)


def test_zero_report_individual_and_suspension_right():
    from nk.admin.deferral import automatic_zero_report_formed, report_suspension_allowed, must_resume_reporting
    assert automatic_zero_report_formed(True, False) and not automatic_zero_report_formed(True, False, individual_non_entrepreneur_activity=True)
    assert report_suspension_allowed(False)['allowed'] and report_suspension_allowed(True)['reasons'] == ['taxable_objects']
    assert report_suspension_allowed(False, ('dormant_register', 'tax_or_social_debt'))['reasons'] == ['dormant_register', 'tax_or_social_debt']
    assert not report_suspension_allowed(False, (), 1096, 1095)['allowed'] and must_resume_reporting(True) and not must_resume_reporting(False)


def test_dormant_scope():
    from nk.admin.registration import is_dormant
    assert is_dormant(12, 'individual_entrepreneur') and is_dormant(12, 'nonresident_permanent_establishment')
    assert not is_dormant(12, 'individual') and not is_dormant(12, reporting_suspended=True) and not is_dormant(11)


def test_registration_deadlines_art64_shift_and_leap():
    from datetime import date
    from nk.admin.registration import registration_deadline
    from nk.admin.obligation import emergency_suspension_end
    wk = lambda d: d.weekday() < 5
    assert registration_deadline('nonresident_pe', date(2026, 2, 27), wk) == date(2026, 3, 30)
    assert registration_deadline('nonresident_insurer_agent', date(2026, 2, 27), wk) == date(2026, 3, 30)
    assert registration_deadline('foreign_company_letter', date(2028, 1, 31), wk) == date(2028, 2, 29)
    assert registration_deadline('trust_manager', date(2026, 3, 2), wk) == date(2026, 3, 9)
    assert emergency_suspension_end(date(2028, 1, 31), False) == date(2028, 2, 29)


def test_vat_registration_required_and_start():
    from datetime import date
    from nk.admin.registration import vat_registration_required, vat_turnover_start
    assert vat_registration_required('legal_entity', 30_000_000, 13_250_001) and not vat_registration_required('legal_entity', 30_000_000, 13_250_000)
    for sub in ('state_institution', 'structural_unit_resident', 'private_practice', 'special_regime', 'individual'):
        assert not vat_registration_required(sub, 1e9, 1e9)
    assert vat_turnover_start('new_ip', date(2026, 5, 4), 2026) == date(2026, 5, 4) and vat_turnover_start('other', date(2026, 5, 4), 2026) == date(2026, 1, 1)


def test_trust_and_heirs_audit():
    from nk.admin.trust import trust_obligor, trust_net_income, manager_individual_options, heir_debt, founder_trust_income
    assert trust_obligor('bank_trust_income', bank_agent_case=True) == 'bank_agent' and trust_obligor('shares') == 'founder'
    assert trust_net_income(2000, 400, reward=100) == 1500
    o = manager_individual_options('legal')
    assert o['rate_art357'] == 0.20 and 1_000_000 * o['rate_art357'] == 200_000
    assert manager_individual_options('legal', 'B')['rate_art363'] and 'rate_art357' not in manager_individual_options('legal', 'B')
    assert 'rate_art357' not in manager_individual_options('resident_individual')
    assert heir_debt(1_000_000, 3_000_000, share=0.5) == 500_000 and heir_debt(900_000, 500_000) == 500_000
    assert founder_trust_income(1000, 150, art=71, manager_nonresident=False) == 1000 and founder_trust_income(1000, 150, art=71) == 850 and founder_trust_income(1000, 150) == 850


def test_closure_entrepreneur_vat():
    from datetime import date
    from nk.admin.closure import closure_conditions_met, entrepreneur_closure_payment_deadline
    assert closure_conditions_met(vat_excess_offset=500_000, kind='entrepreneur') and not closure_conditions_met(vat_excess_offset=500_000)
    assert not closure_conditions_met(tax_debt=1, kind='entrepreneur')
    assert entrepreneur_closure_payment_deadline(date(2026, 3, 1)) == date(2026, 3, 11)


def test_limitation_arbitration_collector_and_start():
    from datetime import date
    from nk.admin.obligation import limitation_expiry, limitation_start_end
    p = date(2026, 12, 31)
    assert limitation_expiry(p, 3) == date(2029, 12, 31)
    assert limitation_expiry(p, 3, arbitration_end=date(2032, 6, 30)) == date(2037, 6, 30)
    assert limitation_expiry(p, 3, collector_service_year=2027) == date(2030, 12, 31)
    assert limitation_expiry(p, 3, collector_service_year=2020) == date(2029, 12, 31)
    assert limitation_start_end('commissioning', date(2026, 12, 31), date(2029, 12, 31)) == date(2029, 12, 31)
    assert limitation_start_end('general', date(2026, 12, 31)) == date(2026, 12, 31)
    # было (пачка p02): по умолчанию перенос 30.06.2035 (суббота) на 02.07.2035; по норме ст. 64 п. 2 ч. 2 переносит срок исполнения налогового
    # обязательства, а не срок исковой давности ст. 65 (задание I5): по умолчанию 30.06.2035. С I9 умолчание снова перенос (развилка Р3.9-К22, решение владельца 10.12.2026: закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется, задание I9):
    # 02.07.2035; без переноса shift_nonworking=False
    assert limitation_expiry(limitation_start_end('export_start', p, date(2030, 6, 30)), 5) == date(2035, 7, 2)
    assert limitation_expiry(limitation_start_end('export_start', p, date(2030, 6, 30)), 5, shift_nonworking=False) == date(2035, 6, 30)
    assert limitation_expiry(limitation_start_end('export_start', p, date(2030, 6, 30)), 5, shift_nonworking=True) == date(2035, 7, 2)


def test_penalty_retroactive_and_unknown_circumstances():
    from nk.admin.obligation import penalty_after_exemption_cancelled, penalty_accrues
    assert round(penalty_after_exemption_cancelled(1_000_000, 0.155, 122, 'bankruptcy_refused')) == 64_760
    assert not penalty_accrues(('horizontal_explanation',)) and penalty_accrues(('horizontal_explanation',), unknown_circumstances=True)


def test_property_restriction_reading_b():
    from nk.admin.measures import property_restriction_amount
    assert property_restriction_amount(5_000_000, 86_500, 20_000_000, appealed=True) == 20_000_000
    assert property_restriction_amount(5_000_000, 86_500, 20_000_000, appealed=True, reading='B') == 25_000_000


def test_delivery_registration_and_notary_reading():
    from datetime import date
    from nk.admin.documents import delivery_date
    from nk.admin.info import notary_reports_contract, notary_reports_separately
    assert delivery_date('electronic', electronic_delivered=date(2026, 5, 2), registered_on_system=False) is None
    assert delivery_date('electronic', electronic_delivered=date(2026, 5, 2)) == date(2026, 5, 2)
    assert not notary_reports_contract(3_000_000, False) and notary_reports_contract(3_000_000, False, reading='B')
    assert notary_reports_separately(4_325_001) and not notary_reports_separately(3_000_000)


def test_refund_schedule_investment_conditions_and_reporting_resumed():
    from nk.admin.vat_refund import refund_schedule_kind
    from nk.admin.deferral import reporting_resumed
    assert refund_schedule_kind('construction', 700e9) == 'lump_55_workdays'
    assert refund_schedule_kind('construction', 700e9, investment_project=False) == 'installments_20'
    assert refund_schedule_kind('construction', 700e9, purchases_after_2024=False) == 'installments_20' and refund_schedule_kind('construction', 700e9, act_after_notice=False) == 'installments_20'
    assert reporting_resumed(True) and reporting_resumed(False, True) and not reporting_resumed(False)


def test_a2_52_limitation_and_separation():
    from datetime import date
    from nk.admin.obligation import limitation_start_end, limitation_expiry
    from nk.admin.closure import closure_conditions_met
    assert limitation_start_end('export_start', date(2026, 12, 31), date(2028, 12, 31)) == date(2028, 12, 31)
    assert limitation_start_end('export_start', date(2026, 12, 31), date(2028, 12, 31), only_common_minerals_water_mud=True) == date(2026, 12, 31)
    base = limitation_expiry(date(2026, 12, 31), 3)
    assert limitation_expiry(date(2026, 12, 31), 3, arbitration_end=date(2032, 6, 30)) == date(2037, 6, 30)
    assert limitation_expiry(date(2026, 12, 31), 3, arbitration_end=date(2032, 6, 30), extension_scope_applies=False) == base
    assert limitation_expiry(date(2026, 12, 31), 3, collector_service_year=2027, extension_scope_applies=False) == base
    assert not closure_conditions_met(vat_excess_offset=500_000)
    assert closure_conditions_met(vat_excess_offset=500_000, kind='separation')
    assert not closure_conditions_met(vat_excess_offset=500_000, tax_debt=1, kind='separation')


def test_overpaid_p3_whole_paid_amount():
    """НК ст. 120 п. 3: госпошлина 10 000, действие не совершено: излишне уплачено 10 000 (часть первая п. 1 дала бы 0)."""
    from nk.admin.vat_refund import overpaid_amount, overpaid_amount_p3
    assert overpaid_amount(10000, 10000) == 0
    assert overpaid_amount_p3('state_duty', 10000, action_not_done=True) == 10000
    assert overpaid_amount_p3('state_duty', 10000) == 0
    assert overpaid_amount_p3('signing_bonus', 500, auction_invalid=True) == 500


def test_overpaid_p3_codes_match_not_refundable():
    """Д2-14 п. 1: каждый вид п. 3 ст. 120 (кроме сбора за радиочастоты и налога нерезидента) есть в NOT_REFUNDABLE; запрет ст. 121 п. 3 пп. 3) не обходится."""
    from nk.admin.vat_refund import OVERPAID_P3_KINDS, NOT_REFUNDABLE, offset_or_refund_allowed
    for k in OVERPAID_P3_KINDS:
        if k not in ('radio_spectrum_fee', 'nonresident_income_tax_treaty'):
            assert k in NOT_REFUNDABLE, k
    assert not offset_or_refund_allowed('signing_bonus')


def test_overpaid_p3_treaty_fork():
    """Р2-1-2: удержано 150 000, по договору возврату подлежит 50 000."""
    from nk.admin.vat_refund import overpaid_amount_p3
    kw = dict(treaty_refund=True, treaty_refundable=50_000)
    assert overpaid_amount_p3('nonresident_income_tax_treaty', 150_000, **kw) == 50_000
    assert overpaid_amount_p3('nonresident_income_tax_treaty', 150_000, reading='A', **kw) == 150_000
    assert overpaid_amount_p3('nonresident_income_tax_treaty', 150_000, treaty_refund=True) == 150_000


def test_closure_report_deadline_razvilka_K4():
    """Р3.9-К4: ст. 75 п. 2, срок подачи ликвидационной отчётности: А три рабочих дня, Б срока нет."""
    from datetime import date
    from nk.admin.closure import closure_report_deadline
    wk = lambda d: d.weekday() < 5
    assert closure_report_deadline('liquidation', date(2026, 6, 10), wk) == date(2026, 6, 15)
    assert closure_report_deadline('liquidation', date(2026, 6, 10), wk, liquidation_reading='A') == date(2026, 6, 15)
    assert closure_report_deadline('liquidation', date(2026, 6, 10), wk, liquidation_reading='B') is None
