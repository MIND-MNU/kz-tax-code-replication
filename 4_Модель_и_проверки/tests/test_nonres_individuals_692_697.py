"""Тесты НК ст. 692-697: ИПН нерезидентов-физлиц."""
from datetime import date
import pytest
from nk.nonres import individuals as i

MRP = 4325


def test_692_rates():
    assert i.source_tax_individual(1_000_000, 'art692_p3') == pytest.approx(100_000)
    cap = 8_500 * MRP
    assert i.source_tax_individual(cap + 1_000, 'art692_p3') == pytest.approx(cap * 0.10 + 150)
    assert i.source_tax_individual(1_000, 'art692_p3', ytd_before=cap) == pytest.approx(150)
    assert i.source_tax_individual(1_000_000, 'other') == pytest.approx(200_000)
    assert i.source_tax_individual(1_000_000, 'other', category='carriage') == pytest.approx(50_000)


def test_692_hub_worker():
    assert i.source_tax_individual(1_000_000, 'art692_p3', astana_hub_worker=True) == 0


def test_692_deadlines_fx():
    assert i.source_withholding_deadline(date(2026, 3, 14)) == date(2026, 4, 25)
    assert i.fx_to_tenge(1000, 500.5) == 500_500


def test_692_foreign_staff():
    assert i.foreign_staff_base(900, 5000) == 900 and i.foreign_staff_base(None, 5000) == 4000


def test_693():
    assert i.art693_taxable_income(1000) == 800
    assert i.art693_taxable_income(1000, benefit_from_non_employer_in_contract=100) == 700
    assert i.art693_taxable_income(1000, documented_income_presented=300) == 800   # 80% - 300 + 300
    assert i.art693_taxable_income(1000, documented_income_presented=300, all_documents_presented=True) == 300
    assert i.art693_per_person(800, 4) == 200 and i.art693_per_person(800, 0) == 0
    # Р2-3-11: пример из Н2.3-8
    assert i.art693_taxable_income(10_000_000, documented_income_presented=2_000_000) == 8_000_000
    assert i.art693_taxable_income(10_000_000, documented_income_presented=2_000_000, reading='B') == 6_000_000
    assert i.art693_per_person(6_000_000, 4, 2) == 1_500_000 and i.art693_per_person(6_000_000, 4, 2, reading='B') == 3_000_000
    assert i.art693_applies(True, True) and not i.art693_applies(True, False) and not i.art693_applies(False, True) and not i.art693_applies(True, True, True)
    assert i.nonresident_unregistered_for_693(False) and i.nonresident_unregistered_for_693(True, True) and not i.nonresident_unregistered_for_693(True)
    assert i.art693_tax(1_000_000) == pytest.approx(100_000)
    assert i.art693_tax(1_000, ytd_before=8_500 * MRP) == pytest.approx(150)


def test_694_695():
    assert i.quarterly_report_deadline(1, 2026) == date(2026, 5, 15) and i.quarterly_report_deadline(4, 2026) == date(2027, 2, 15)
    assert i.self_assessed_tax(1_000_000) == pytest.approx(200_000) and i.self_assessed_tax(1_000_000, 'insurance') == pytest.approx(150_000)
    assert i.self_assessed_payment_deadline(date(2027, 7, 1), reading_64='A') == date(2027, 7, 11)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert i.self_assessed_payment_deadline(date(2027, 7, 1)) == date(2027, 7, 12)   # 11.07.2027 воскресенье


def test_696():
    assert i.immigrant_min_income(12) == 40 * MRP * 12 == 2_076_000
    assert i.immigrant_excess(6_000_000, 12) == 6_000_000 - 2_076_000 - 14 * MRP * 12
    assert i.immigrant_excess(2_500_000, 12) == 0
    r = i.immigrant_tax(6_000_000, 12)
    assert r['tax_min'] == pytest.approx(415_200) and r['tax_excess'] == pytest.approx(639_480) and r['total'] == pytest.approx(1_054_680)
    assert i.immigrant_tax(1_200_000, 12)['excess'] == 0
    assert i.immigrant_refund(415_200, 240_000) == {'to_pay': 0.0, 'lost': 175_200}
    assert i.immigrant_refund(415_200, 500_000) == {'to_pay': 84_800, 'lost': 0.0}
    assert i.immigrant_excess_payment_deadline(date(2027, 7, 1), reading_64='A') == date(2027, 7, 11)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert i.immigrant_excess_payment_deadline(date(2027, 7, 1)) == date(2027, 7, 12)


def test_697():
    assert i.individual_declaration_deadline(2026) == date(2027, 7, 1)
    # А2-55: выезд сам срок не сдвигает (п. 1 ч. 2 право), обязанность до выезда только у трудового иммигранта (п. 2 ч. 3)
    assert i.individual_declaration_deadline(2026, departed=date(2026, 9, 1)) == date(2027, 7, 1)
    assert i.individual_declaration_deadline(2026, departed=date(2026, 9, 1), immigrant=True) == date(2026, 9, 1)
    assert i.individual_declaration_deadline(2026, departed=date(2026, 9, 1), uses_right=True) == date(2026, 9, 1)
    assert i.individual_declaration_deadline(2026, departed=date(2026, 9, 1), uses_right=True, returned_before_july1=True) == date(2027, 7, 1)
    assert i.immigrant_declaration_required(500, 400) and not i.immigrant_declaration_required(400, 400)


def test_692_p8_no_documents_fork_a2_54():
    assert i.foreign_staff_base(None, 10_000_000) == 8_000_000
    assert i.foreign_staff_base(None, 10_000_000, reading='B') is None
    assert i.foreign_staff_base(900, 10_000_000, reading='B') == 900
