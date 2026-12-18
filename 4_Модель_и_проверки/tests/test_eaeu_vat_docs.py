from datetime import date
from nk.eaeu.vat_docs import *


def test_all():
    assert export_invoice_deadline(date(2026, 3, 1)) == date(2026, 3, 26)   # было 21.03.2026 без переноса; с I10 перенос: 21-23.03 праздники, 24-25.03 выходные (закон «О праздниках» ст. 5)
    assert export_invoice_deadline(date(2026, 3, 1), reading_64='A') == date(2026, 3, 21) and tolling_invoice_date(date(2026, 4, 2)) == date(2026, 4, 2)
    assert len(invoice_required_fields_eaeu()) == 2
    assert leasing_invoice_amounts(1000, 900, 100) == {'invoice_amount': 900, 'reward_line': 100}
    assert leasing_invoice_amounts(500, 900, 100) == {'invoice_amount': 400, 'reward_line': 100}
    assert leasing_invoice_amounts(500, 900, 0)['invoice_amount'] == 500
    assert leasing_invoice_amounts(500, 900, 100, reading='B')['invoice_amount'] == 500
    assert importer_resale_invoice_deadline(date(2026, 3, 31), True) == date(2026, 4, 20) and importer_resale_invoice_deadline(date(2026, 12, 31), True) == date(2027, 1, 20)
    assert importer_resale_invoice_deadline(date(2026, 3, 31), False, date(2026, 5, 5)) == date(2026, 5, 5)
    assert import_vat_payer('third_state_owner') == 'собственник' and import_vat_payer('commission_third_state') == 'комиссионер или поверенный'
    assert import_vat_payer('fair_without_contracts') == 'организатор торговли'
    assert fair_notice_deadline(date(2026, 3, 16)) == date(2026, 3, 2)
    assert commission_import_credit(100, True, True) == {'buyer_credit': 100, 'agent_credit': 0.0} and commission_import_credit(100, True, False)['buyer_credit'] == 0
    assert commission_turnover(50) == 50 and commission_turnover(500_000, False, sale_value=10_000_000) == 10_000_000
    assert commission_import_date(date(2026, 5, 1)) == date(2026, 5, 1) and commission_invoice_supplier_status('commission') == 'комиссионер' and commission_invoice_supplier_status('agency') == 'поверенный'


def test_art530():
    assert import_period(date(2026, 3, 15)) == (2026, 3) and import_period(None, date(2026, 5, 2)) == (2026, 5)
    assert import_notice_deadline(2026, 3) == date(2026, 4, 20) and import_notice_deadline(2026, 12) == date(2027, 1, 20)
    assert import_vat_payment_deadline(2026, 3) == date(2026, 4, 20) and import_vat_payment_deadline(2026, 3, date(2026, 6, 10)) == date(2026, 7, 20)
    assert paper_notice_required(True, False, False) and paper_notice_required(False, True, False) and not paper_notice_required(False, False, False)
    assert confirmation_deadline(date(2026, 3, 2), False) == date(2026, 3, 16) and confirmation_deadline(date(2026, 3, 2), True) == date(2026, 3, 5)
    # было 20.12.2026 (воскресенье); по НК ст. 64 п. 2 ч. 2 срок переносится на 21.12.2026 (пачка p06)
    assert refusal_fix_deadline(date(2026, 3, 1)) == date(2026, 3, 16) and price_increase_notice_deadline(date(2026, 11, 5)) == date(2026, 12, 21)
    assert lease_documents_schedule(True)[0] == 'пп. 1)-4)'
    assert lease_documents_schedule(False)[0] == 'пп. 2), 3), 4)'


def test_art531_533():
    import pytest
    assert export_notice_confirmation_deadline(date(2026, 3, 2)) == date(2026, 3, 16)
    r = export_vat_due_without_notice(date(2026, 1, 1), date(2026, 7, 1), False, 1_000_000, 0.16)
    assert r == {'overdue': True, 'vat': 160_000.0}
    assert not export_vat_due_without_notice(date(2026, 1, 1), date(2026, 6, 30), False, 1e6, 0.16)['overdue']
    assert not export_vat_due_without_notice(date(2026, 1, 1), date(2026, 12, 1), True, 1e6, 0.16)['overdue']
    assert export_vat_refund_after_late_notice(160_000, 5_000, True) == {'vat_refund': 160_000, 'penalties_refund': 0.0, 'penalties_kept': 5_000}
    assert withdraw_by_self(False) and not withdraw_by_self(True)
    assert withdrawal_method('error') == 'удаление' and withdrawal_method('base_change') == 'замена' and withdrawal_method('wrong_authority') == 'изменение'
    assert amendment_allowed(False, False) and not amendment_allowed(True, False) and not amendment_allowed(False, True)
    assert return_of_goods_treatment(False, True) == 'не отражается' and return_of_goods_treatment(True, False) == 'удаление (отзыв)' and return_of_goods_treatment(False, False) == 'замена заявления'
    assert import_vat_not_charged(True) and import_vat_not_charged(False, True) and not import_vat_not_charged()


def test_residual_511_519():
    a, b = date(2026, 3, 1), date(2026, 6, 1)
    assert auxiliary_service_place('KZ') == 'KZ'
    assert lease_import_date(b, a) == b and lease_import_date(a, b, payment_due_before_import=True) == b and lease_import_date(a, b, payment_due_before_import=True, first=False) == a
    assert lease_import_date(a, b, early_final_settlement=date(2029, 1, 1), first=False) == date(2029, 1, 1)
    assert lease_import_date(a, b, lease_terms_violated_or_terminated_after_3y=True) == b
    assert loan_in_kind_export_value(100, 90, 80) == 100 and loan_in_kind_export_value(None, 90, 80) == 90 and loan_in_kind_export_value(None, None, 80) == 80
    assert export_turnover_correction_period(2026, 5) == (2026, 5)
    assert barter_import_value(None, None, 70) == 70 and barter_import_value(None, 60, 70) == 60 and barter_import_value(50, 60, 70) == 50
    assert tolling_import_value(10_000_000, 2_000_000) == 12_000_000
    assert lease_import_value(300) == 300 and lease_import_value(300, payments_due_before_transfer=900) == 900 and lease_import_value(300, 900, first_date=False) == 300
    assert lease_import_value(0, first_date=False, early_repayment_total=1000, repaid_without_reward=400) == 600
    assert lease_import_value(0, terminated_or_violated=True, goods_value=1000, payments_taxed_before=300, reward_to_date=50) == 750
    assert authority_correction_allowed(True, False) and authority_correction_allowed(False, True) and not authority_correction_allowed(False, False)
    assert price_increase_correction_base(100, 130, True) == 30 and price_increase_correction_base(100, 130, False) == 0 and price_increase_correction_base(100, 80, True) == 0


def test_return_of_goods_other_reason():
    from nk.eaeu.vat_docs import return_of_goods_treatment as r
    assert r(True, True) == 'не отражается'
    assert r(True, True, reason='excess_shipped') == 'общий порядок отзыва (ст. 532)'


def test_e2_15():
    from nk.eaeu.vat import export_lease_turnover_per_payment as e
    from nk.eaeu.vat_docs import lease_import_value as l
    assert e(36_000_000, 36) == 1_000_000
    assert l(1_000_000, excise=50_000) == 1_050_000 and l(1_000_000, first_date=False, excise=50_000) == 1_000_000
