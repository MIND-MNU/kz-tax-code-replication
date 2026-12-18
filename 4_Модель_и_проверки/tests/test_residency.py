from datetime import date
import pytest
from nk.residency import *


def test_scope_221():
    assert taxed_in_kz(True, False) and taxed_in_kz(False, True)
    assert not taxed_in_kz(False, False)
    assert taxed_in_kz(False, False, pe_activity_related=True, has_pe=True)
    assert not taxed_in_kz(False, False, pe_activity_related=True, has_pe=False)


def test_individual_222():
    st = [(date(2026, 1, 1), date(2026, 6, 30))]
    d = days_in_kz_12_months(st, date(2026, 12, 31))
    assert d == 181 and not permanent_stay(d)
    assert permanent_stay(183) and not permanent_stay(182)
    assert permanent_stay(90, aifc_investment_resident=True) and not permanent_stay(89, aifc_investment_resident=True)
    # скользящее окно: период заканчивается в 2026, захватывает конец 2025
    assert days_in_kz_12_months([(date(2025, 7, 1), date(2025, 12, 31)), (date(2026, 1, 1), date(2026, 3, 31))], date(2026, 6, 30)) == 274
    assert center_of_interests_in_kz(True, None, True)
    assert center_of_interests_in_kz(True, True, True) and not center_of_interests_in_kz(True, False, True)
    assert not center_of_interests_in_kz(False, True, True) and not center_of_interests_in_kz(True, True, False)
    assert special_resident('military_abroad', True) and not special_resident('military_abroad', False)
    with pytest.raises(ValueError):
        special_resident('tourist', True)
    assert individual_resident(10, special_case='study_treatment_abroad', citizen_or_applicant=True)
    assert individual_resident(200)
    assert individual_resident(10, True, True, True)
    assert not individual_resident(10, True, False, True)


def test_legal_entity_223_225():
    assert legal_entity_resident(True) and legal_entity_resident(False, True) and not legal_entity_resident(False, False)
    assert nonresident(False) and nonresident(True, resident_by_treaty=False) and not nonresident(True)


def test_confirmation_224_232():
    assert confirmation_period('individual_event', event_date=date(2026, 5, 10)) == (date(2026, 5, 10), date(2026, 12, 31))
    assert confirmation_period('calendar_year', year=2025) == (date(2025, 1, 1), date(2025, 12, 31))
    assert confirmation_period('legal_first_year', registration_date=date(2026, 3, 1))[1] == date(2026, 12, 31)
    assert confirmation_year_allowed(2026, 2026) and not confirmation_year_allowed(2027, 2026)
    assert mutual_agreement_deadlines(date(2026, 1, 10))['review_until'] == date(2026, 2, 24)


def test_max_days_over_all_windows_art222():
    from nk.residency import max_days_in_kz
    st = [(date(2025, 3, 1), date(2025, 10, 31))]
    assert days_in_kz_12_months(st, date(2026, 12, 31)) == 0
    assert max_days_in_kz(st, 2026) == 245 and permanent_stay(max_days_in_kz(st, 2026))
