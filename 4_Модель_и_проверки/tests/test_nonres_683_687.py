"""Тесты НК ст. 683-687: КПН у источника, сроки, прирост стоимости."""
from datetime import date
import pytest
from nk.nonres import withholding as w

MRP = 4325


def test_683_amount_no_deductions_and_681():
    inc = [('other', 1_000_000, False), ('carriage', 1_000_000, False), ('other', 500_000, True)]
    assert w.withholding_amount(inc) == pytest.approx(200_000 + 50_000)
    assert w.withholding_amount(inc, haven=True) == pytest.approx(400_000)


def test_683_moments():
    assert w.withholding_moment(True, False, payment_day=date(2026, 5, 7)) == date(2026, 5, 7)
    assert w.withholding_moment(False, True, year_end=2026) == date(2027, 3, 31)
    assert w.withholding_moment(False, False) is None


def test_683_royalty_support():
    assert w.royalty_base(1000, 200, True) == 1000
    assert w.royalty_base(1000, 200, False) == 1200


def test_683_own_funds_and_agents():
    assert w.agent_paid_from_own_funds(100)['obligation_fulfilled'] and w.agent_paid_from_own_funds(100)['taxed_again'] == 0
    assert w.is_tax_agent('ip') and w.is_tax_agent('resident_legal_entity') and w.is_tax_agent('service_company_pp10') and w.is_tax_agent('debtor_pp10_no_trust')
    assert w.is_tax_agent('gain_payer', payer_is_individual=True) and not w.is_tax_agent('gain_payer', security_deal_on_exchange=True, payer_is_individual=True)
    assert w.is_tax_agent('gain_payer', security_deal_on_exchange=True) and not w.is_tax_agent('nonresident_without_presence')


def test_683_split_contract():
    parts = [(600, True), (400, False)]
    assert w.split_contract_income(parts, 1000) == 600
    assert w.split_contract_income(parts, 1000, distribution_reasonable=False) == 1000
    assert w.split_contract_income(parts, 1000, documented=False) == 1000


def test_684_deadlines():
    assert w.transfer_deadline('paid', date(2026, 3, 10), reading_64='A') == date(2026, 4, 25)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert w.transfer_deadline('paid', date(2026, 3, 10)) == date(2026, 4, 27)   # 25.04.2026 суббота -> 27.04.2026
    assert w.transfer_deadline('paid', date(2026, 12, 31)) == date(2027, 1, 25)
    assert w.transfer_deadline('advance', date(2026, 2, 5)) == date(2026, 3, 26)   # было 25.03.2026; с I10 перенос: 24-25.03.2026 выходные (закон «О праздниках» ст. 5)
    assert w.transfer_deadline('resident_supply', date(2026, 11, 30)) == date(2026, 12, 25)
    assert w.transfer_deadline('accrued_unpaid', date(2026, 12, 31), year_of_deduction=2026) == date(2027, 4, 12)   # было 10.04.2027 (суббота); с I10 перенос (НК ст. 64 п. 2 ч. 2)
    assert w.transfer_deadline('accrued_unpaid', date(2026, 12, 31), year_of_deduction=2026, reading_64='A') == date(2027, 4, 10)
    assert w.transfer_deadline('accrued_unpaid', date(2026, 12, 31), 2026, maturity=date(2027, 4, 10)) == date(2027, 4, 12)   # было 10.04.2027 (суббота); с I10 перенос
    assert w.transfer_deadline('accrued_unpaid', date(2026, 12, 31), 2026, maturity=date(2027, 4, 11)) == date(2027, 5, 25)
    with pytest.raises(ValueError):
        w.transfer_deadline('x', date(2026, 1, 1))


def test_684_loans_and_amend():
    for k in ('maturity', 'after_24_months', 'issue', 'repayment_to_foreign_account', 'issue_payment'):
        assert w.loan_transfer_deadline(k, date(2026, 6, 3)) == date(2026, 7, 25)
    with pytest.raises(ValueError):
        w.loan_transfer_deadline('x', date(2026, 6, 3))
    assert w.amend_and_refund_allowed(True, 500) == 500 and w.amend_and_refund_allowed(False, 500) == 0 and w.amend_and_refund_allowed(True, -5) == 0


def test_685_686():
    assert w.report_deadline(1, 2026) == date(2026, 5, 15) and w.report_deadline(2, 2026, reading_64='A') == date(2026, 8, 15)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert w.report_deadline(2, 2026) == date(2026, 8, 17) and w.report_deadline(3, 2026) == date(2026, 11, 16)   # 15.08 сб, 15.11 вс
    assert w.report_deadline(3, 2026, reading_64='A') == date(2026, 11, 15) and w.report_deadline(4, 2026) == date(2027, 3, 31)
    assert w.nonresident_branch_declaration_deadline(2026) == date(2027, 3, 31)


def test_687_gain():
    assert w.gain_base('property', 150, 100) == 50 and w.gain_base('property', 80, 100) == 0
    assert w.gain_base('resident_securities', 80, 100) == -20
    assert w.gain_base('resident_asset_shares', 150, 100, kz_asset_share=0.5) == 50
    assert w.gain_base('nonresident_asset_shares', 150, 100, kz_asset_share=0.49) == 0
    assert w.gain_base('property', 150, 100, documented_cost=False) == 150
    assert w.gain_tax(50_000_000) == pytest.approx(7_500_000)
    assert w.gain_tax(50_000_000, haven=True) == pytest.approx(10_000_000)
    assert w.gain_tax(50_000_000, exempt_681_pp4_or_pp9=True) == 0 and w.gain_tax(-5) == 0


def test_687_resident_payments():
    assert w.resident_pays_for_nonresident_deadline(date(2026, 8, 12)) == date(2026, 9, 25)
    assert w.resident_report_deadline(2, 2026) == date(2026, 8, 17)   # было 15.08.2026 (суббота) без переноса; с I10 перенос (НК ст. 64 п. 2 ч. 2)
    assert w.resident_report_deadline(4, 2026) == date(2027, 2, 15)
    r = w.resident_voluntary_payment(date(2026, 3, 3), 100)
    assert r['deadline'] == date(2026, 4, 25) and r['deductible'] == 0
    # Р2-3-9: налоговый орган 28.02, резидент 05.03
    a, b = date(2026, 2, 28), date(2026, 3, 5)
    assert w.resident_voluntary_payment(a, 100)['deadline'] == date(2026, 3, 25)
    assert w.resident_voluntary_payment(a, 100, 'B', b)['deadline'] == date(2026, 4, 25)
    assert w.resident_voluntary_report_deadline(a) == w.resident_voluntary_report_deadline(a, 'B', b) == date(2026, 5, 15)
    assert w.resident_voluntary_report_deadline(date(2026, 3, 28)) == date(2026, 5, 15)
    assert w.resident_voluntary_report_deadline(date(2026, 3, 28), 'B', date(2026, 4, 3)) == date(2026, 8, 17)   # было 15.08.2026 (суббота); с I10 перенос
    with pytest.raises(ValueError):
        w.resident_voluntary_payment(a, 100, 'B')
    c = w.info_chain_deadlines(date(2026, 3, 2))
    assert c['to_tax_office'] == date(2026, 4, 17) and c['to_resident'] == date(2026, 4, 24)


def test_684_fx_rate_date_b2_45():
    assert w.fx_rate_date('paid', payment_day=date(2026, 3, 10)) == date(2026, 3, 10)
    assert w.fx_rate_date('loan_p2', payment_day=date(2026, 3, 10)) == date(2026, 3, 10)
    assert w.fx_rate_date('accrued_deducted', deduction_year=2026) == date(2026, 12, 31)
    assert w.fx_rate_date('prepayment', accrual_day=date(2026, 5, 20)) == date(2026, 5, 20)
    assert w.fx_rate_date('delivery', accrual_day=date(2026, 6, 1)) == date(2026, 6, 1)
    with pytest.raises(ValueError):
        w.fx_rate_date('paid')
    rates = {('USD', date(2026, 5, 20)): 500.0, ('USD', date(2026, 12, 31)): 520.0}
    inc = [('other', 1000.0, 'USD', False)]
    assert w.withholding_amount_fx(inc, rates, 'prepayment', accrual_day=date(2026, 5, 20)) == pytest.approx(0.20 * 500_000)
    assert w.withholding_amount_fx(inc, rates, 'accrued_deducted', deduction_year=2026) == pytest.approx(0.20 * 520_000)


def test_resident_branch_agent_by_decision():
    # НК ст. 692 п. 9 пп. 4) ч. 2: подразделение резидента - агент только по решению резидента
    assert not w.is_tax_agent('resident_branch')
    assert w.is_tax_agent('resident_branch', branch_designated_by_resident=True, tax='ИПН')
    assert w.is_tax_agent('resident_branch', branch_designated_by_resident=True) is False   # Б2-52: по КПН (ст. 683 п. 7) решения резидента нет
    assert w.is_tax_agent('resident_branch', branch_designated_by_resident=True, tax='КПН') is False
    assert w.is_tax_agent('resident_legal_entity')


def test_p4_and_agent_text_forks():
    """Б3-33, Р3.2-3, Р3.2-4: рус и каз тексты ст. 681 пп. 4) и ст. 683 п. 7 пп. 4)."""
    from nk.nonres.exemptions import _p4
    kw = dict(open_trades_on_kz_exchange=True, in_official_list_on_sale_day=True)
    assert _p4(individual=True, **kw) and not _p4(individual=False, **kw)
    assert not _p4(individual=True, text='kaz', **kw) and _p4(individual=False, text='kaz', **kw)
    assert w.is_tax_agent('resident_legal_entity') and not w.is_tax_agent('resident_legal_entity', text='kaz')
    assert w.is_tax_agent('resident_legal_entity', text='kaz', tax='ИПН')   # А2-67: НК ст. 692 п. 9 пп. 4), казахский текст верен
    assert 0.15 * 10_000_000 == 1_500_000 and 0.15 * 100_000_000 == 15_000_000
