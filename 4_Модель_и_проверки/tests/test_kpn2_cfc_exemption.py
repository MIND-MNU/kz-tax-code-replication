"""Тесты НК ст. 333, 334."""
import pytest
from nk.kpn2 import cfc_exemption as c


def test_333():
    assert c.double_taxation_methods() == c.ELIMINATION_METHODS and len(c.ELIMINATION_METHODS) == 4


def test_334_conditions():
    assert c.exemption_condition_met('indirect_via_resident') and not c.exemption_condition_met('indirect_via_resident', holds=False)
    assert c.exemption_condition_met('indirect_via_non_controlled_person') and c.exemption_condition_met('aifc_investment_resident')
    assert c.exemption_condition_met('pe_taxed_at_20_in_cfc_state', effective_rate=0.20) and not c.exemption_condition_met('pe_taxed_at_20_in_cfc_state', effective_rate=0.199)
    assert not c.exemption_condition_met('taxed_at_20_in_controlled_person_state') and c.exemption_condition_met('taxed_at_20_in_controlled_person_state', effective_rate=0.25)
    assert c.exemption_condition_met('passive_income_share_below_20', passive_share=0.19) and not c.exemption_condition_met('passive_income_share_below_20', passive_share=0.20)
    assert not c.exemption_condition_met('passive_income_share_below_20', passive_share=0.1, haven_registered=True)
    assert not c.exemption_condition_met('passive_income_share_below_20')
    with pytest.raises(ValueError):
        c.exemption_condition_met('x')


def test_334_applies_and_docs():
    assert c.exemption_applies([False, True], True) and not c.exemption_applies([False, False], True)
    assert not c.exemption_applies([True], False) and not c.exemption_applies([True], True, False)
    assert len(c.required_documents('pe_taxed_at_20_in_cfc_state')) == 4 and len(c.required_documents('pe_taxed_at_20_in_cfc_state', True)) == 6
    assert len(c.required_documents('passive_income_share_below_20', True)) == 2 and c.required_documents('aifc_investment_resident') == []
    assert len(c.required_documents('taxed_at_20_in_controlled_person_state', True)) == 6
