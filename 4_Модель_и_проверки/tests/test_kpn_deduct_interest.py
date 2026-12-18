import pytest
from nk.kpn import deduct_interest as I


def test_thin_cap():
    # СК 400, СО 200, ПК 4: 2 x 4 = 8 x (Б+В+Г)
    assert I.interest_limit(10, 5, 0, 0, 2, 400, 200) == 12 + 2 * 4 * 5
    assert I.interest_limit(10, 5, 0, 0, 0, 400, 200, financial=True) == 10 + 2 * 7 * 5
    assert I.interest_limit(10, 5, 0, 0, 0, -50, 200) == 10          # СК отрицательный = 0
    assert I.interest_limit(10, 5, 0, 0, 0, 100, 0) == 10
    assert I.interest_deduction(30, 10, 5, 0, 0, 0, 400, 200) == 30
    assert I.interest_deduction(100, 10, 5, 0, 0, 0, 400, 200) == 50


def test_paid_basis_and_nonresident():
    assert I.interest_paid_basis(70, 100) == 70 and I.interest_paid_basis(150, 100) == 100
    assert I.related_nonresident_services_deduction(500, 10000) == 300
    assert I.related_nonresident_services_deduction(100, 10000) == 100


def test_obligations_and_claims():
    assert I.paid_obligation_deduction(100, 16) == 84
    assert I.written_off_claim_deduction('liquidation', 100, 100) == 100
    assert I.written_off_claim_deduction('court', 100, 60) == 60
    assert I.written_off_claim_deduction('bankruptcy', 40, 60) == 40
    assert I.written_off_claim_deduction('court', 100, 60, recognized_doubtful=True) == 0
    with pytest.raises(ValueError):
        I.written_off_claim_deduction('x', 1, 1)


def test_doubtful():
    assert I.doubtful_claim_deduction(1, 1000, 2.9) == 0
    assert I.doubtful_claim_deduction(1, 1000, 3) == 1000
    assert I.doubtful_claim_deduction(2, 1000, 3, acquisition_cost=700) == 300
    assert I.doubtful_claim_deduction(3, 1000, 4) == 1000
    assert I.doubtful_claim_deduction(4, 1000, 4, penalties_income=80) == 80
    assert I.doubtful_claim_deduction(1, 1000, 4, bank_with_provisions=True) == 0
    assert I.doubtful_claim_deduction(1, 1000, 4, documented=False) == 0


def test_a66_limits():
    assert I.paid_obligation_deduction(1_200_000, previously_recognized_income=1_000_000) == 1_000_000
    assert I.written_off_claim_deduction('liquidation', 1_160_000, 1_000_000) == 1_000_000
    assert I.written_off_claim_deduction('court', 100, 100, sold_with_enterprise=True) == 0
    assert I.doubtful_claim_deduction(1, 1_160_000, 3, previously_recognized_income=1_000_000) == 1_000_000
    assert I.doubtful_claim_deduction(3, 1000, 4, acquisition_cost=700, previously_recognized_income=0) == 700
    assert I.doubtful_claim_deduction(1, 500_000, 4, debtor_kind='individual') == 0


def test_a66b_dates_and_liabilities():
    from datetime import date
    assert I.writeoff_deduction_date(date(2026, 3, 1), date(2026, 5, 1)) == date(2026, 5, 1)
    assert I.doubtful_claim_start('seller', 'loan', date(2024, 3, 31)) == date(2024, 4, 1)
    assert I.doubtful_claim_start('seller', 'other', None, date(2024, 2, 2)) == date(2024, 2, 2)
    assert I.doubtful_claim_start('assignee', 'other', date(2024, 1, 10), assignment_date=date(2024, 6, 1)) == date(2024, 6, 1)
    assert I.avg_liabilities([{'total': 100, 'excluded': 40}, {'total': 200}]) == 130
