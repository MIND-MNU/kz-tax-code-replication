"""Тесты НК ст. 679-682: доходы нерезидента из источников в РК, не доходы, не облагаемые, ставки у источника."""
from datetime import date
import pytest
from nk.nonres import source_income as s, exemptions as e, rates as r

MRP = 4325


def test_p1_services_abroad_and_financial():
    assert s.services_abroad_income('аудиторские')
    assert not s.services_abroad_income('юридические', 'представительство и защита прав в судах, арбитраже, третейском суде')
    assert not s.services_abroad_income('юридические', 'нотариальные')
    assert s.services_abroad_income('юридические', 'договорная работа')
    assert not s.services_abroad_income('строительные')
    assert s.is_financial_service('банковская деятельность', 'кредит')
    assert not s.is_financial_service('страховой рынок', 'страхование')
    assert s.is_financial_service('страховой рынок', 'посредничество')
    assert not s.is_financial_service('банковская деятельность', 'переводные операции', True)
    assert s.is_financial_service('банковская деятельность', 'переводные операции', False)
    assert not s.is_financial_service('торговля')


def test_p1_pp4_haven():
    assert s.tax_haven_income(True)
    assert not s.tax_haven_income(True, tourist_service_to_individual_in_haven=True)
    assert not s.tax_haven_income(True, airport_activity=True)
    assert s.tax_haven_income(False, other_income_by_article=True)


def test_p1_pp5_pp6_advance_unpaid():
    assert s.advance_income(1000, 13) == 1000
    assert s.advance_income(1000, 12) == 0
    assert s.advance_income(1000, 3, liquidating=True, liquidation_report_date_reached=True) == 1000
    assert s.advance_liquidation_amount(1000, 300) == 700
    assert s.advance_liquidation_amount(1000, 300, actually_satisfied_until_check_end=1200) == 0
    assert s.unpaid_to_resident_income(500, 13) == 500 and s.unpaid_to_resident_income(500, 12) == 0


def test_p1_pp7_gain():
    assert s.gain_source_kind('resident_securities') and s.gain_source_kind('property_registered')
    assert s.gain_source_kind('nonresident_shares', 0.5) and not s.gain_source_kind('nonresident_shares', 0.49)
    assert not s.gain_source_kind('movable')


def test_p1_pp8_9_10_claims():
    assert s.claim_assignment_income_assignor(120, 100) == 20
    assert s.claim_assignment_income_assignor(90, 100) == 0
    assert s.claim_assignment_income_assignor(150, 100, recognized_before=20) == 30
    assert s.claim_assignment_income_buyer(200, 150) == 50 and s.claim_assignment_income_buyer(100, 150) == 0
    # было: пп. 9) вычитал ранее признанную разницу (0); по норме абзац о ранее признанной разнице стоит внутри пп. 10) (НК ст. 679 п. 1 пп. 9), 10)):
    # вариант 'A' вся разница 50, прежнее чтение recognized_reading='B'
    assert s.claim_assignment_income_buyer(200, 150, 50) == 50 and s.claim_assignment_income_buyer(200, 150, 50, recognized_reading='B') == 0
    assert s.claim_assignment_income_buyer_bank(130, 100) == 30
    # Б2-42: контрагент без ПУ и не резидент: дохода из источников в РК нет
    assert s.claim_assignment_income_assignor(120_000_000, 100_000_000, assignee_is_resident_or_pe=False) == 0
    assert s.claim_assignment_income_buyer(200, 150, seller_is_resident_or_pe=False) == 0
    assert s.claim_assignment_income_buyer_bank(130, 100, seller_is_resident_or_pe=False) == 0
    assert s.claim_income_buyer(200, 130, 100, True, seller_is_resident_or_pe=False) == 0
    assert s.claim_income_buyer(200, 130, 100, True) == 30 and s.claim_income_buyer(200, 130, 100, False) == 100


def test_p1_pp11_22():
    assert s.penalty_income(True) and not s.penalty_income(True, True) and not s.penalty_income(False)
    assert s.dividend_income('resident') and s.dividend_income('pif_kz') and not s.dividend_income('nonresident')
    assert s.interest_income(True, False) and not s.interest_income(True, True, False) and s.interest_income(True, True, True)
    assert not s.interest_income(False, False)
    assert s.rent_income(True) and not s.rent_income(True, financial_lease=True) and not s.rent_income(False)
    assert s.international_carriage(True, True)
    assert not s.international_carriage(True, True, main_pipeline=True)
    assert not s.international_carriage(True, False, only_outside_kz=True)
    assert not s.international_carriage(False, True, only_inside_kz=True)


def test_p1_pp23_34_individuals():
    assert s.individual_employment_income(True) and s.individual_employment_income(False, True) and not s.individual_employment_income(False)
    assert s.director_fee_income(True) and not s.director_fee_income(False)
    assert s.material_benefit_income('списание_долга', 100, True, True) == 100
    assert s.material_benefit_income('списание_долга', 100, True, False) == 0
    assert s.material_benefit_income('списание_долга', 100, False, False) == 100
    assert s.material_benefit_income('другое', 100, False) == 100      # перечень открытый (Б2-43)
    assert s.material_benefit_income('другое', 100, True, False) == 0
    assert s.culture_sport_income(True) and not s.culture_sport_income(False)
    assert s.gratuitous_income(1000) == 1000
    assert s.gratuitous_income(1000, from_resident_individual_to_nonresident_individual=True) == 0
    assert s.gratuitous_income(None, is_work_or_service=True, expenses_for_work=300) == 300
    assert s.gratuitous_income(None, state_corp_value=700, quote_value=800) == 700
    assert s.gratuitous_income(None, quote_value=800, appraisal_value=900) == 800
    assert s.gratuitous_income(None, appraisal_value=900) == 900
    assert s.gratuitous_income(500, state_corp_value=700, inherited=True) == 700   # унаследованное: по Госкорпорации/котировке, не по балансу
    assert s.gratuitous_income(None) == 0
    assert s.trust_management_income(True, False) and not s.trust_management_income(True, True)


def test_p1_pp39_loans():
    assert s.financial_loan_income(12, 1000, unpaid_principal_on_due=300) == 300
    assert s.financial_loan_income(12, 1000, schedule_unpaid=[100, 50]) == 150
    assert s.financial_loan_income(36, 1000, unpaid_principal_on_due=400) == 400
    assert s.financial_loan_income(61, 1000) == 1000
    assert s.financial_loan_income(61, 1000, bank_loan=True) == 0
    assert s.financial_loan_income(12, 0, repayment_payments_to_foreign_account=70, provide_payments_to_foreign_account=30) == 100
    assert s.financial_loan_income(12, 0, interest_free_from_resident_to_unaffiliated=True, market_rate=0.1, payment_for_issue=1000) == 100


def test_p2_payment_date():
    assert s.payment_date(date(2026, 5, 1)) == date(2026, 5, 1)
    assert s.payment_date(None, date(2026, 6, 1)) == date(2026, 6, 1)
    assert s.payment_date(None, None, tp_dividend_period_end=2026) == date(2027, 3, 31)


def test_680():
    assert e.tax_paid_by_agent_not_income(True, 100) == 100 and e.tax_paid_by_agent_not_income(False, 100) == 0
    d = e.director_compensation_limit(100_000, 500_000, 300_000, 200_000, days_in_kz=10, days_abroad=5)
    assert d['housing_abroad'] == 300_000 and d['per_day_kz'] == 6 * MRP * 10 and d['per_day_abroad'] == 8 * MRP * 5
    assert d['total'] == 100_000 + 300_000 + 200_000 + 6 * MRP * 10 + 8 * MRP * 5
    d = e.director_compensation_limit(0, 0, 0, 0, days_in_kz=41, days_abroad=41)
    assert d['per_day_kz'] == 6 * MRP * 40 and d['per_day_abroad'] == 8 * MRP * 40
    d = e.director_compensation_limit(0, 0, 0, 0, 3, 3, same_as_residence=True)
    assert d['per_day_abroad'] == 0 and d['per_day_kz'] > 0
    d = e.director_compensation_limit(10, 10, 10, 10, 0, 0, travel_documented=False, housing_documented=False)
    assert d['total'] == 0
    assert e.charter_contribution_not_income(True) and e.charter_contribution_not_income(False, True)
    assert e.goods_supply_not_income(900, None, total_price=900) == (900, 0.0)
    assert e.goods_supply_not_income(800, 100, price_split_in_contract=True) == (800, 100)
    assert e.goods_supply_not_income(800, 100, price_split_in_contract=False, total_price=900) == (900, 0.0)
    assert e.gov_event_costs_not_income(True, True, True) and not e.gov_event_costs_not_income(True, False, True)


def test_681():
    n = e.not_taxed_681
    assert n('1', accrued_interest_paid_by_resident_buyer=True) and not n('1')
    assert n('2', international_financial_lease=True) and not n('2')
    assert n('3', crude_quality_adjustment_pipeline_export=True)
    assert n('4', individual=True, open_trades_on_kz_exchange=True, in_official_list_on_sale_day=True)
    assert not n('4', individual=False, open_trades_on_kz_exchange=True, in_official_list_on_sale_day=True)
    assert n('5', work_abroad=True) and not n('5', work_abroad=True, is_679_p1_pp3=True) and not n('5', work_abroad=True, linked_to_pe_in_kz=True)
    assert not n('5', work_abroad=True, is_679_p1_pp4=True) and not n('5', work_abroad=True, is_679_p1_pp5=True)
    assert n('6', oda_operator_paid=True, kind_ok=True, employee_of_operator=True) and not n('6', oda_operator_paid=True, kind_ok=True)
    assert n('7', in_official_list_on_accrual_date=True, traded_in_year_by_government_criteria=True)
    assert not n('7', in_official_list_on_accrual_date=True)
    # было: payer='other' давал False; по норме значение вне перечня отвергается (ValueError), иной плательщик: payer='' (НК ст. 681 пп. 8))
    assert n('8', payer='aoo') and n('8', payer='aifc') and n('8', payer='nko_of_aoo') and not n('8', payer='')
    # было: 'aoo_services' при activity_by_art15_p2_pp9=False давал False; по норме абзац второй пп. 8) освобождает любой доход от АОО (НК ст. 681 пп. 8))
    assert n('8', payer='aoo_services') and n('8', payer='aoo_services', activity_by_art15_p2_pp9=False)
    ok = dict(issuer_resident=True, years_held=3.1)
    assert n('9', **ok) and not n('9', issuer_resident=True, years_held=3.0)
    assert not n('9', holder_haven_resident=True, **ok)
    assert not n('9', issuer_is_subsoil_user=True, **ok)
    assert n('9', issuer_is_subsoil_user=True, subsoil_user_only_by_water_or_common_minerals=True, **ok)
    assert n('9', subsoil_assets_share=0.5, **ok) and not n('9', subsoil_assets_share=0.51, **ok)
    assert n('10', property_transferred_by_oda_operator=True)
    h = dict(payer_astana_hub=True, kind_ok=True, acquired_for_priority_ict=True)
    assert n('11', year=2028, **h) and not n('11', year=2029, **h) and not n('11', payee_haven=True, **h)
    assert n('12', aoo_paid=True, kind_ok=True, employee_of_nonres_contractor_directly_doing=True) and not n('12', aoo_paid=True, kind_ok=True)
    assert n('13', payer_astana_hub=True, payee_legal_entity=True, for_priority_ict=True)
    assert not n('13', payer_astana_hub=True, payee_legal_entity=True, for_priority_ict=True, payee_haven=True)
    kw = dict(payer_astana_hub=True, payee_legal_entity=True, for_priority_ict=True)
    assert n('13', year=2030, **kw) and not n('13', year=2030, reading='B', **kw) and n('13', year=2028, reading='B', **kw)
    assert n('14', gain_on_sale_of_them=True) and n('15', international_card_settlements=True) and not n('15')


@pytest.mark.parametrize('cat,rate', [('other', .20), ('insurance', .15), ('reinsurance', .05), ('carriage', .05),
                                       ('gain_dividend_interest_royalty', .15), ('royalty_interest', .15), ('loan_or_debt_interest', .10), ('gambling', .10)])
def test_682_flat(cat, rate):
    assert r.tax_at_source(cat, 1_000_000) == pytest.approx(1_000_000 * rate)


def test_682_tiers():
    cap = 230_000 * MRP
    assert r.tax_at_source('dividend_25', cap) == pytest.approx(cap * 0.05)
    assert r.tax_at_source('dividend_25', cap + 1_000) == pytest.approx(cap * 0.05 + 150)
    cap8 = 8_500 * MRP
    assert r.tax_at_source('art693_p3', cap8) == pytest.approx(cap8 * 0.10)
    assert r.tax_at_source('art693_p3', cap8 + 1_000) == pytest.approx(cap8 * 0.10 + 150)


def test_682_special():
    assert r.tax_at_source('other', 100, haven=True) == 20 and r.tax_at_source('insurance', 100, haven=True) == 20
    assert r.tax_at_source('gain_dividend_interest_royalty', 100, treaty_rate=0.05) == 5
    assert r.tax_at_source('dividend_25', 100, astana_hub_art17=True) == 5
    assert r.tax_at_source('gain_dividend_interest_royalty', 100, astana_hub_art17=True, year=2029) == 15
    assert r.tax_at_source('other', 100, astana_hub_art17=True) == 20      # п. 3: только прирост стоимости и дивиденды
    assert r.tax_at_source('gain_dividend_interest_royalty', 100, astana_hub_art17=True, haven=True) == 20
    assert r.tax_at_source('gain_dividend_interest_royalty', 100, astana_hub_art17=True, haven=True, haven_priority=False) == 5
    assert r.tax_at_source('other', 100, has_pe=True) == 20
    assert r.tax_at_source('other', 100, has_pe=True, pe_exclusion_whole_article=True) == 0
    assert r.tax_at_source('other', -5) == 0
    with pytest.raises(ValueError):
        r.tax_at_source('x', 1)


def test_682_categories():
    assert r.category_of_679(12, share_25=True) == 'dividend_25' and r.category_of_679(12) == 'gain_dividend_interest_royalty'
    assert r.category_of_679(13, loan=True) == 'loan_or_debt_interest' and r.category_of_679(14) == 'loan_or_debt_interest'
    assert r.category_of_679(18) == 'insurance' and r.category_of_679(19) == 'reinsurance' and r.category_of_679(20) == 'carriage'
    assert r.category_of_679(32) == 'gambling' and r.category_of_679(2) == 'other' and r.category_of_679(8) == 'other'
    assert r.category_of_679(7) == 'gain_dividend_interest_royalty'
    assert r.category_of_679(15) == r.category_of_679(13) == 'royalty_interest'
    # Ж2-11: «Астана Хаб» (п. 3) 5% только прирост и дивиденды, роялти и вознаграждения 15%
    assert r.tax_at_source('gain_dividend_interest_royalty', 100, astana_hub_art17=True) == 5
    assert r.tax_at_source('royalty_interest', 100, astana_hub_art17=True) == 15


def test_simple_kinds():
    assert s.simple_kind_income(1, sold_in_kz=True) and s.simple_kind_income(1, located_in_kz_foreign_trade=True) and not s.simple_kind_income(1)
    for pp, k in [(2, 'performed_in_kz'), (17, 'real_estate_in_kz'), (18, 'risk_in_kz'), (19, 'risk_in_kz'), (21, 'demurrage_over_laytime'), (22, 'in_kz'),
                  (26, 'allowance_for_living_in_kz'), (29, 'paid_by_resident_pension_fund'), (30, 'pension_annuity'), (32, 'is_winnings'),
                  (33, 'independent_services_in_kz'), (35, 'is_derivative_income'), (37, 'islamic_investment_deposit'), (38, 'other_activity_in_kz')]:
        assert s.simple_kind_income(pp, **{k: True}) and not s.simple_kind_income(pp, **{k: False})


def test_director_per_day_forks_b2_44():
    from nk.nonres import exemptions as e
    mrp = 4325
    assert e.director_compensation_limit(0, 0, 0, 0, 45, 0, reading='B')['per_day_kz'] == 0
    assert e.director_compensation_limit(0, 0, 0, 0, 45, 0)['per_day_kz'] == 6 * mrp * 40 == 1_038_000
    # Р2-3-25: одна буква и умолчание для резидента и нерезидента (Б2-48)
    from nk.ipn.non_income import per_diem_taxable
    for rd in ('A', 'B'):
        exempt_res = 45 * 6 * mrp - per_diem_taxable(45 * 6 * mrp, 45, reading=rd)
        assert exempt_res == e.director_compensation_limit(0, 0, 0, 0, 45, 0, reading=rd, per_day_kz_paid=45 * 6 * mrp)['per_day_kz']
    # суточные: меньшее из выплаченного и предела
    assert e.director_compensation_limit(0, 0, 0, 0, 10, 0, per_day_kz_paid=100_000)['per_day_kz'] == 100_000
    assert e.director_compensation_limit(0, 0, 0, 0, 10, 0, per_day_kz_paid=9_000_000)['per_day_kz'] == 6 * mrp * 10
    # оговорка о месте проживания
    assert e.director_compensation_limit(0, 0, 0, 0, 3, 3, same_as_residence=True)['per_day_kz'] == 6 * mrp * 3
    # А2-61: вариант C (по образцу ст. 370 пп. 17): при совпадении места не освобождается вся компенсация
    a = e.director_compensation_limit(200_000, 0, 0, 0, 3, 0, same_as_residence=True)
    assert a['total'] == 200_000 + 77_850
    assert e.director_compensation_limit(200_000, 0, 0, 0, 3, 0, same_as_residence=True, residence_reading='B')['total'] == 200_000
    assert e.director_compensation_limit(200_000, 0, 0, 0, 3, 0, same_as_residence=True, residence_reading='C')['total'] == 0
    assert e.director_compensation_limit(0, 0, 0, 0, 3, 3, same_as_residence=True, residence_reading='B')['per_day_kz'] == 0
