"""Б3-45: расхождения смысла рус/каз в закодированных нормах, переключатели text (Н3.4-26...Н3.4-29, Р3.4-7...Р3.4-10)."""
import pytest
from nk.ipn.income_kinds import worker_noncash_income
from nk.ipn.agent_source import reduction_unconditional
from nk.nds.credit import credit_adjustment_land
from nk.nonres.treaty_agent import article706_conditions


def test_372_p3_pp5_services():
    # услуга за плату 400 000 при расходах 1 000 000: рус доход 600 000 (ИПН 10% = 60 000), каз пп. 5) не применяется
    assert worker_noncash_income(services_price=400_000, services_cost=1_000_000) == 600_000
    assert worker_noncash_income(services_price=400_000, services_cost=1_000_000, services_text='kaz') == 0
    # безвозмездная услуга: оба текста дают расходы работодателя
    assert worker_noncash_income(services_price=0, services_cost=1_000_000, services_text='kaz') == 1_000_000
    with pytest.raises(ValueError):
        worker_noncash_income(services_text='x')


def test_435_pp3_annuity():
    assert reduction_unconditional(435, 3, 5_000_000, annuity_not_prepension=True) == 5_000_000
    assert reduction_unconditional(435, 3, 5_000_000, annuity_not_prepension=True, text='kaz') == 0.0
    assert reduction_unconditional(435, 3, 5_000_000, annuity_not_prepension=False, text='kaz') == 5_000_000


def test_484_p6_formula():
    assert credit_adjustment_land(10_000_000, 1_000, 10_000) == 1_000_000
    assert credit_adjustment_land(10_000_000, 1_000, 10_000, text='kaz') == 100_000_000


def test_706_pp4_final_recipient():
    ok = dict(treaty_ratified=True, residency_doc_on_time=True, residency_doc_valid=True, income_linked_to_pe=False)
    assert article706_conditions(final_recipient=True, **ok) is True
    assert article706_conditions(final_recipient=True, text='kaz', **ok) is False
    assert article706_conditions(final_recipient=False, text='kaz', **ok) is True
    assert article706_conditions(final_recipient=False, **ok) is False
