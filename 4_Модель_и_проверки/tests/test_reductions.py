import pytest
from nk.ipn.reductions import (cfc_exempt, cfc_reduction_ratio, cfc_taxable_profit, late_claim_allowed, reduction_400)


def test_cfc_exempt_conditions():
    assert cfc_exempt(pe_effective_rate=0.10)
    assert not cfc_exempt(pe_effective_rate=0.0999)
    assert cfc_exempt(controlled_person_effective_rate=0.12)
    assert cfc_exempt(indirect_via_resident=True)
    assert cfc_exempt(passive_share=0.19)
    assert not cfc_exempt(passive_share=0.20)
    assert not cfc_exempt(passive_share=0.05, preferential_jurisdiction=True)
    assert not cfc_exempt(indirect_via_resident=True, has_documents=False)
    assert cfc_exempt(mfc_investor_resident=True)


def test_cfc_formula():
    assert cfc_reduction_ratio(1000, 200, 800) == 250
    assert cfc_reduction_ratio(-5, 200, 800) == 0
    assert cfc_reduction_ratio(1000, 200, 0) == 0


def test_cfc_taxable():
    assert cfc_taxable_profit(1000, [(200, 800)], 100) == 650
    assert cfc_taxable_profit(1000, [(200, 800)], 100, preferential_jurisdiction=True) == 1000
    assert cfc_taxable_profit(1000, exempt=True) == 0
    assert cfc_taxable_profit(1000, direct_amounts=5000) == 0


def test_reduction_shares():
    assert reduction_400(4, 100, hold_years=3.1, subsoil_share=0.5) == 100
    assert reduction_400(4, 100, hold_years=3.0) == 0
    assert reduction_400(4, 100, hold_years=5, subsoil_share=0.51) == 0
    assert reduction_400(4, 100, hold_years=5, issuer_is_subsoil=True) == 0
    assert reduction_400(5, 100, hold_years=5, preferential_resident=True) == 0
    assert reduction_400(5, 100, hold_years=5) == 100


@pytest.mark.parametrize('sub', [1, 2, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24])
def test_reduction_simple(sub):
    assert reduction_400(sub, 123.0) == 123.0


def test_reduction_6_exchange():
    assert reduction_400(6, 10) == 10
    assert reduction_400(6, 10, listed_on_kz_exchange_open_trading=False) == 0


def test_late_claim():
    assert late_claim_allowed(2026, 2026) and late_claim_allowed(2026, 2027)
    assert not late_claim_allowed(2026, 2028) and not late_claim_allowed(2026, 2025)


from nk.ipn.reductions import DEDUCTION_ORDER, social_deduction_full


def test_social_deduction_full_stacks():
    mrp = 4325
    assert social_deduction_full(inv12=True) == 5000 * mrp
    assert social_deduction_full(category_882=True, disabled_children_under_18=2) == 882 * mrp * 3
    assert social_deduction_full(inv12=True, adopted_under_18=1, foster_children=1) == (5000 + 882 * 2) * mrp
    assert social_deduction_full(disabled_children_under_18=2, guardian_excluded=True) == 0
    assert DEDUCTION_ORDER[0] == 'социальные платежи'


def test_cfc_share_and_losses():
    """НК ст. 335 п. 2, ст. 399 п. 1: доля участия Д и убытки Уб."""
    assert cfc_taxable_profit(1_000_000_000, share=0.3) == 300_000_000
    assert cfc_taxable_profit(1000, prior_losses=400, share=0.5) == 300
    assert cfc_taxable_profit(1000, passive_share=0.2, share=0.5) == 100


def test_subsoil_boundary_texts_r35_1():
    """Р3.5-1: при доле имущества недропользователей ровно 50% русский текст даёт освобождение, казахский нет."""
    assert reduction_400(4, 100, hold_years=5, subsoil_share=0.5, text='rus') == 100
    assert reduction_400(4, 100, hold_years=5, subsoil_share=0.5, text='kaz') == 0
    assert reduction_400(5, 100, hold_years=5, subsoil_share=0.4999, text='kaz') == 100


def test_cfc_ipn_readings_h3_2_27():
    from nk.ipn.reductions import cfc_ipn
    assert cfc_ipn(10_000_000) == cfc_ipn(10_000_000, 'B') == 1_000_000          # ниже 8 500 МРП = 36 762 500: оба 10%
    assert cfc_ipn(100_000_000) == 13_161_875 and cfc_ipn(100_000_000, 'B') == 10_000_000
    assert cfc_ipn(1_000_000_000) == 148_161_875 and cfc_ipn(1_000_000_000, 'B') == 100_262_500
    assert cfc_ipn(-5) == 0
