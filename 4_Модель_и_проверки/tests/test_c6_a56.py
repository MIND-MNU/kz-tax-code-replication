"""С-6, таблица A № 56: развилка Р3.9-A56 (НК ст. 282 п. 3 и п. 4), малый баланс при безвозмездной передаче."""
from nk.kpn.fixed_assets import small_balance_deduction


def test_a56_reading_a_no_deduction_on_gratuitous():
    assert small_balance_deduction(1_000_000, gratuitous=True) == 0.0


def test_a56_reading_b_small_balance_deducted():
    assert small_balance_deduction(1_000_000, gratuitous=True, reading_282='B') == 1_000_000


def test_a56_not_gratuitous_unchanged():
    assert small_balance_deduction(1_000_000) == small_balance_deduction(1_000_000, reading_282='B') == 1_000_000
    assert small_balance_deduction(300 * 4325, gratuitous=True, reading_282='B') == 0.0
