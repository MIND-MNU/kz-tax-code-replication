"""Тесты НК ст. 320 и 323."""
import pytest
from nk.kpn2 import provisions as p


def test_323_bank():
    assert p.bank_provision_deduction(100, 'loans') == 100
    for a in p.PROVISION_ASSETS_BANK:
        assert p.bank_provision_deduction(100, a) == 100
    assert p.bank_provision_deduction(100, 'securities') == 0
    assert p.bank_provision_deduction(100, 'loans', to_related_party=True) == 0
    assert p.bank_provision_deduction(100, 'loans', is_national_development_institute_with_holding_control=True) == 0
    assert p.bank_provision_deduction(100, 'loans', bought_from_distressed_portfolio_agency=True) == 0
    assert p.bank_provision_deduction(100, 'loans', bought_from_distressed_portfolio_agency=True, year=2030) == 100
    assert p.bank_provision_deduction(100, 'loans', ifrs_and_regulator_rules_followed=False) == 0


def test_323_others():
    assert p.mfo_provision_deduction(100, True, special_fund_guarantee_in_period=30) == 70
    assert p.mfo_provision_deduction(100, False) == 0 and p.mfo_provision_deduction(100, True, pawnshop=True) == 0
    assert p.mfo_provision_deduction(100, True, to_related_party=True) == 0
    assert p.mfo_provision_deduction(100, True, to_related_party=True, credit_partnership_member_loan=True) == 100
    assert p.lender_org_provision_deduction(100, special_fund_guarantee_in_period=40) == 60
    assert p.lender_org_provision_deduction(100, is_finance_lease=True) == 0 and p.lender_org_provision_deduction(100, to_related_party=True) == 0
    assert p.holding_provision_deduction(100, 'loans', 80) == 80 and p.holding_provision_deduction(100, 'loans', 500, special_fund_guarantee_in_period=20) == 80
    assert p.holding_provision_deduction(100, 'securities', 500) == 0 and p.holding_provision_deduction(100, 'loans', 500, is_listed_entity=False) == 0
    assert p.holding_provision_deduction(100, 'loans', 500, to_related_party=True) == 0
    assert p.holding_provision_deduction(100, 'loans', 500, to_related_party=True, credit_partnership_asset=True) == 100


def test_k1_11_holding_doubtful_or_hopeless():
    """К-1.11: НК ст. 323 п. 4: вычет только по провизиям против сомнительных и безнадёжных активов, условных обязательств (оба текста)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    rus = (root / 'sources/nk/st_0323.txt').read_text(encoding='utf-8').splitlines()[24]
    assert rus.startswith('4. Национальный управляющий холдинг')
    assert 'имеют право на вычет суммы расходов по созданию провизий (резервов) против следующих сомнительных и безнадежных активов, условных обязательств' in rus
    kaz = (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').splitlines()[5653]
    assert kaz.lstrip().startswith('4. Ұлттық басқарушы холдингтің') and 'мынадай күмәнді және үмітсіз активтерге, шартты міндеттемелерге:' in kaz
    for a in p.HOLDING_ASSETS:
        assert p.holding_provision_deduction(100, a, 100) == 100                                   # умолчание прежнее: актив отнесён к сомнительным или безнадёжным
        assert p.holding_provision_deduction(100, a, 100, doubtful_or_hopeless=True) == 100
        assert p.holding_provision_deduction(100, a, 100, doubtful_or_hopeless=False) == 0         # было 100: условия не было
    assert p.holding_provision_deduction(100, 'loans', 500, to_related_party=True, credit_partnership_asset=True, doubtful_or_hopeless=False) == 0
    assert p.holding_provision_deduction(100, 'loans', 80, special_fund_guarantee_in_period=30, doubtful_or_hopeless=True) == 70
    assert p.holding_provision_deduction(100, 'loans', 80, special_fund_guarantee_in_period=30, doubtful_or_hopeless=False) == 0


def test_320_p1():
    assert p.release_income('performance', 1000, performed_share=0.4) == 400
    assert p.release_income('claim_reduction', 1000, reduced_claim_share=0.25) == 250
    assert p.release_income('ecl_reassessment', 1000, ecl_reassessment_decrease_deducted=70) == 70
    with pytest.raises(ValueError):
        p.release_income('x', 1)


def test_320_p2():
    for c in ('liquidated_debtor', 'court_declared', 'disability_or_death', 'ip_bankrupt', 'assignment_negative_difference', 'accounting_writeoff'):
        assert p.not_income_case(c)
    assert p.not_income_case('enforcement_returned', 2026) and not p.not_income_case('enforcement_returned', 2027) and not p.not_income_case('other')
    assert p.forgiveness_not_income(80, 1000) == {'not_income': 80, 'excess': 0}
    assert p.forgiveness_not_income(150, 1000) == {'not_income': 100, 'excess': 50}
    assert p.forgiveness_not_income(150, 1000, 'mfo') == {'not_income': 150, 'excess': 0}
    assert p.forgiveness_not_income(250, 1000, 'mfo') == {'not_income': 200, 'excess': 50}
    assert p.forgiveness_not_income(100, 1000, 'mfo', year=2027) == {'not_income': 0, 'excess': 100}
    assert p.forgiveness_not_income(150, 1000, 'mortgage_refinancing') == {'not_income': 100, 'excess': 50}


def test_320_former_bank():
    ok = dict(issued_before_2009_10_01=True, in_list_2019=True, within_list_amount=True, has_required_document=True, credit_bureau=True, primary_doc=True, credit_register=True, not_insider=True)
    assert p.former_bank_forgiveness_not_income(ok) and not p.former_bank_forgiveness_not_income(ok, 2030)
    for k in ok:
        bad = dict(ok); bad[k] = False
        assert not p.former_bank_forgiveness_not_income(bad)
    assert p.former_bank_income_2029(500, 800) == 500 and p.former_bank_income_2029(900, 800) == 800 and p.former_bank_income_2029(500, 800, 2028) == 0


def test_forgiveness_pp8_pp9_reading():
    # Р2-3-13: организация п. 3 ст. 323, база 100 000, прощено 8 000 + 7 000
    a = p.forgiveness_pp8_pp9(8_000, 7_000, 100_000, 100_000)
    b = p.forgiveness_pp8_pp9(8_000, 7_000, 100_000, 100_000, reading='B')
    assert a == {'not_income': 15_000, 'excess': 0}
    assert b == {'not_income': 10_000, 'excess': 5_000}


def test_accounting_writeoff_by_art323_para():
    assert p.not_income_case('accounting_writeoff', 2027, art323_para=1) and p.not_income_case('accounting_writeoff', 2027, art323_para=4)
    assert not p.not_income_case('accounting_writeoff', 2027, art323_para=2) and not p.not_income_case('accounting_writeoff', 2027, art323_para=3)
    assert p.not_income_case('accounting_writeoff', 2027)



def test_bank_provision_distressed_portfolio_until_2029():
    assert p.bank_provision_deduction(1_000_000, 'loans', bought_from_distressed_portfolio_agency=True, year=2028) == 0
    assert p.bank_provision_deduction(1_000_000, 'loans', bought_from_distressed_portfolio_agency=True, year=2029) == 1_000_000


def test_former_bank_forgiveness_reading():
    assert p.former_bank_forgiveness_not_income({}, reading='A', debt_kind='principal') and not p.former_bank_forgiveness_not_income({}, reading='B')
    assert not p.former_bank_forgiveness_not_income({}, 2030, reading='A')
    with pytest.raises(ValueError):     # было False молча, по норме иной долг пунктом 4 не охвачен, значение вне перечня отвергается (ст. 320 п. 4)
        p.former_bank_forgiveness_not_income({}, reading='A', debt_kind='fine')


def test_former_bank_until_2030():
    from nk.kpn2 import provisions as p
    assert p.bank_provision_deduction(100, 'loans', year=2029, is_bank=False, former_bank=True) == 100
    assert p.bank_provision_deduction(100, 'loans', year=2030, is_bank=False, former_bank=True) == 0
    assert p.bank_provision_deduction(100, 'loans', year=2026, is_bank=False) == 0
