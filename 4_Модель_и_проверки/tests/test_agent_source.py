from datetime import date
import pytest
from nk.ipn.agent_source import (UNCONDITIONAL, agent_paid_from_own_funds_fulfills, agent_return_deadline,
                                 base_deduction_split, reduction_funeral, reduction_listed_dividends,
                                 reduction_lottery, reduction_lph, reduction_maternity, reduction_unconditional,
                                 reduction_vocational, taxable_at_source, transfer_deadline)

MRP = 4325


def test_lph_limit_and_excess():
    assert reduction_lph(200 * MRP) == 200 * MRP
    assert reduction_lph(382 * MRP) == pytest.approx(282 * MRP + 100 * MRP * 0.8)
    assert reduction_lph(100 * MRP, documents=False) == 0


def test_lph_taxed_remainder_is_continuous():
    lo, hi = reduction_lph(282 * MRP), reduction_lph(282 * MRP + 1)
    assert hi - lo == pytest.approx(0.8)      # сверх предела уменьшается 80% превышения: налогом облагается 20%
    assert reduction_lph(282 * MRP) - reduction_lph(282 * MRP - 1) == pytest.approx(1.0)


def test_caps():
    assert reduction_funeral(100 * MRP) == 94 * MRP
    assert reduction_funeral(10 * MRP) == 10 * MRP
    assert reduction_lottery(7 * MRP) == 6 * MRP
    assert reduction_vocational(20 * MRP) == 12 * MRP
    assert reduction_listed_dividends(100, True) == 100 and reduction_listed_dividends(100, False) == 0
    assert reduction_maternity(100, 30) == 70 and reduction_maternity(10, 30) == 0


def test_registry_sizes():
    assert len(UNCONDITIONAL) == 9 + 4 + 4 + 14 + 2 + 6 + 5 + 9
    assert reduction_unconditional(433, 1, 55.0) == 55.0
    with pytest.raises(KeyError):
        reduction_unconditional(432, 13, 1)


@pytest.mark.parametrize('kind,exp', [('worker', 100 - 10 - 5 - 3 - 2), ('gph', 100 - 10 - 5 - 3 - 2),
                                      ('pension', 90), ('insurance', 100 - 10 - 3), ('other', 100 - 10 - 3)])
def test_taxable_at_source(kind, exp):
    assert taxable_at_source(kind, 100, 10, 5, 3, 2) == exp


def test_taxable_floor():
    assert taxable_at_source('worker', 10, 50) == 0


def test_base_deduction_priority():
    full = 30 * MRP
    assert base_deduction_split(full * 2, 1000) == (full, 0)
    assert base_deduction_split(full / 2, 1e9) == (full / 2, full / 2)
    assert base_deduction_split(0, 100) == (0, 100)


def test_deadlines():
    assert transfer_deadline(date(2026, 1, 31)) == date(2026, 2, 25)
    assert agent_return_deadline(date(2026, 3, 31)) == date(2026, 5, 15)
    assert agent_return_deadline(date(2026, 12, 31)) == date(2027, 2, 15)
    assert agent_paid_from_own_funds_fulfills()


def test_maternity_capped_12_mrp():
    """НК ст. 429 пп. 8): уменьшение не более 12 МРП (51 900 тг при МРП 4325)."""
    assert reduction_maternity(1_000_000, 700_000) == 51_900


def test_a95_clauses():
    from nk.ipn.agent_source import base_deduction_carryover
    assert reduction_unconditional(436, 9, 3000000, moral_damage=1000000) == 2000000
    assert reduction_unconditional(429, 1, 100, customs_officer=True) == 0
    assert reduction_unconditional(429, 4, 100, conditions_met=False) == 0
    assert reduction_unconditional(436, 8, 100, is_wages=True) == 0
    assert reduction_unconditional(436, 11, 100, child_age=16) == 0
    assert reduction_unconditional(436, 11, 100, child_age=15) == 100
    assert reduction_unconditional(436, 5, 100, excluded_payer=True) == 0
    assert base_deduction_carryover(50, True) == 0 and base_deduction_carryover(50, True, True) == 50
    assert base_deduction_carryover(50, False) == 50


def test_social_support_limit_at_source_433():
    from nk.ipn.agent_source import reduction_unconditional as r
    assert r(433, 1, 3_000_000, social_support=True) == 2_798_275
    assert r(433, 1, 3_000_000) == 3_000_000
    assert r(433, 1, 1_000_000, social_support=True, social_support_already=2_000_000) == 798_275
