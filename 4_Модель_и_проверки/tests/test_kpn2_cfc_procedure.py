"""Тесты НК ст. 335 п. 9-16."""
from datetime import date
from nk.kpn2 import cfc_procedure as c


def test_documents_and_deadlines():
    for k in c.DOCUMENT_SETS:
        assert len(c.confirming_documents(k)) >= 2
    assert c.transformation_document_deadline(date(2027, 3, 31)) == date(2027, 4, 14)
    assert not c.benefits_apply_to_cfc_profit() and c.applies_to_pe_of_cfc()
    assert c.audited_statements_deadline(date(2027, 1, 1)) == date(2027, 9, 8)
    assert c.recalculation_method_after_deadline(False) == 'art335_p4' and c.recalculation_method_after_deadline(True) == 'compare_with_approved_statements'
    assert c.liability_for_omission() == 'liability_under_RK_laws'


def test_relief():
    assert c.impossible_to_obtain_information(2, True, True)
    assert not c.impossible_to_obtain_information(1, True, True) and not c.impossible_to_obtain_information(2, False, True) and not c.impossible_to_obtain_information(2, True, False)
    assert c.relief_from_liability_and_penalties(True, True, True)
    assert not c.relief_from_liability_and_penalties(False, True, True) and not c.relief_from_liability_and_penalties(True, False, True) and not c.relief_from_liability_and_penalties(True, True, False)
    assert c.request_to_authorized_body_allowed(True) and not c.request_to_authorized_body_allowed(False)
