from datetime import date
import pytest
from nk.ipn.asset_declaration import *


def test_mrp():
    assert mrp_for(2027) == 4325
    with pytest.raises(ValueError):
        mrp_for(2026)


def test_must_declare():
    assert not must_declare(True)
    assert must_declare(True, foreign_bank_cash=4_325_001) and not must_declare(True, foreign_bank_cash=4_325_000)
    assert must_declare(True, foreign_broker_cash=1) and not must_declare(True, foreign_broker_cash=0)     # порога по брокерским счетам нет (Н2-4-34)
    for flag in ('registered_foreign_property', 'investment_gold', 'foreign_company_share', 'housing_construction_share', 'foreign_securities_or_derivatives',
                 'foreign_intellectual_property', 'qualifying_foreign_receivable_or_payable', 'other_property_declared'):
        assert must_declare(True, **{flag: True}), flag
    assert not must_declare(False, investment_gold=True)
    assert must_declare(False, special_law_duty=True)
    assert not must_declare(True, investment_gold=True, exempt=True)
    assert exempt_foreign_staff(True, True) and exempt_foreign_staff(True, False, True) and not exempt_foreign_staff(False, True)


def test_cash_and_debts():
    assert cash_to_report(50_000_000) == 43_250_000 and cash_to_report(50_000_000, cap_reading='all') == 50_000_000 and cash_to_report(1000) == 1000
    assert debt_reportable(between_individuals_notarised=True) and debt_reportable(with_entity_has_act_and_contract=True) and debt_reportable(court_decision_in_force=True)
    assert not debt_reportable(with_entity_has_act_and_contract=True, to_bank_or_mfo=True) and not debt_reportable()
    assert not debt_reportable(between_individuals_notarised=True, crowdfunding_mfca=True)
    assert debt_value(100, True) == 100 and debt_value(100, False) == 0
    assert other_property_allowed(5_000_000, True, False) and not other_property_allowed(5_000_000, True, True)
    assert not other_property_allowed(4_325_000, True, False) and not other_property_allowed(9_000_000, False, False)


def test_dates_kinds():
    assert reporting_date(2027) == date(2026, 12, 31) and deadline(2026) == date(2026, 9, 15) and deadline(2026, True) is None
    assert kind(True) == 'первоначальная' and kind(False, True) == 'очередная' and kind(False) == 'повторно не представляется'
    assert kind(False, amends_prior=True) == 'дополнительная' and kind(False, by_notice=True) == 'дополнительная по уведомлению'
    assert repeat_allowed(True, False) and repeat_allowed(False, True) and not repeat_allowed(False, False)


def test_misc():
    assert who_files(True) == 'законный представитель' and who_files(False) == 'само лицо'
    assert authority_fallback_date(2027) == date(2026, 12, 31) and data_published_by(2027) == date(2027, 6, 1)


def test_v2_14_authority_fallback_date():
    """В2-14: сведения на 31 декабря года, предшествующего году обязательства (НК ст. 422 п. 5 ч. 2)."""
    from datetime import date
    from nk.ipn.asset_declaration import authority_fallback_date
    assert authority_fallback_date(2026) == date(2025, 12, 31)
    assert 1000 * 4325 == 4325000 and 5000000 - 4325000 == 675000
