"""М-1 часть 30: обязательный список аудитора 5 (docs/v4/m1_neizvestno.md), модуль kpn. Варианты _3vl через by_cases3, в каждом тесте полный перебор
доопределений незаданных фактов против исходной функции."""
from datetime import date
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.kpn import core as C, deduct_general as G, deduct_interest as I, deduct_other as O, deductions as D, fixed_assets as F, reduction_337 as R


def _check(fn3, fn, fixed: dict, facts: dict, adapt=None):
    """Полный перебор: каждый факт задан одним из своих значений или UNKNOWN. Вариант _3vl обязан дать известный исход тогда и только тогда, когда
    основная функция даёт один исход на всех доопределениях незаданных фактов, и этот исход обязан совпасть."""
    names = list(facts)
    n = 0
    for vals in product(*[facts[k] + (UNKNOWN,) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN]
        outs = set()
        for comp in product(*[facts[k] for k in unknown]):
            kw = dict(given, **dict(zip(unknown, comp)))
            outs.add(fn(**fixed, **(adapt(kw) if adapt else kw)))
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and got == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
        n += 1
    return n


TF = (True, False)


def test_330_357_npo_social_unknown_part30():
    """НК ст. 15 п. 1, ст. 330, ст. 357 п. 2 пп. 3), 5): строка 62 списка."""
    facts = {'is_npo': TF, 'meets_social_sphere_conditions': TF, 'sez_participant': TF, 'invest_holder': TF, 'hub_participant': TF}
    for income, year in product((10_000_000.0, -5.0), (2026, 2027)):
        assert _check(R.npo_social_kpn_3vl, R.npo_social_kpn, {'taxable_income': income, 'year': year}, facts) == 3 ** 5
    assert R.npo_social_kpn_3vl(10_000_000) is UNKNOWN
    assert R.npo_social_kpn_3vl(10_000_000, True, True) is UNKNOWN                      # основная функция дала бы (2 000 000, 0)
    assert R.npo_social_kpn_3vl(10_000_000, True, True, sez_participant=False, invest_holder=False, hub_participant=False) == (2_000_000, 0.0)
    assert R.npo_social_kpn_3vl(10_000_000, True, True, sez_participant=True) == (500_000, 500_000)
    assert R.npo_social_kpn_3vl(10_000_000, meets_social_sphere_conditions=False) == (2_000_000, 2_000_000)   # ст. 15 п. 1 не выполнена: 20% при любом остальном
    assert R.npo_social_kpn_3vl(10_000_000, False, True) == (500_000, 500_000)          # не НКО в социальной сфере: 5% при любом остальном
    assert R.npo_social_kpn_3vl(10_000_000, False) is UNKNOWN                           # 5% или 20%
    assert R.npo_social_kpn_3vl(-1.0) == (0.0, 0.0)
    assert R.npo_social_kpn_3vl(UNKNOWN, True, True) is UNKNOWN
    assert R.npo_social_kpn_3vl(10_000_000, False, incomes=(100e6, 85e6, 6e6, 0)) == (500_000, 500_000)
    assert R.npo_social_kpn_3vl(10_000_000, False, incomes=(100e6, 85e6, 0, 0)) == (2_000_000, 2_000_000)
    assert R.npo_social_kpn_3vl(10_000_000, False, incomes=(100e6, 85e6, None, 0)) is UNKNOWN


def test_328_chapter32_unknown_part30():
    """НК ст. 328, 330, 331: строка 63 списка."""
    kw = {'total_income': 30_000_000.0, 'total_expenses': 14_000_000.0, 'excluded': 10_000_000.0}
    facts = {'meets_social_sphere_conditions': TF, 'disabled_status': TF, 'disabled_count': (0, 3, 10), 'income_share_participation': (0.0, 1.0)}
    for art in (329, 330, 331):
        assert _check(R.npo_chapter32_tax_3vl, R.npo_chapter32_tax, dict(kw, chosen_article=art), facts) == 3 * 3 * 4 * 3
    assert R.npo_chapter32_tax_3vl(330, 30_000_000, 14_000_000) is UNKNOWN              # основная функция дала бы 3 200 000 (условие «нет»)
    assert R.npo_chapter32_tax_3vl(330, 30_000_000, 14_000_000, meets_social_sphere_conditions=True) == 0.0
    assert R.npo_chapter32_tax_3vl(330, 30_000_000, 14_000_000, meets_social_sphere_conditions=False) == 3_200_000
    assert round(R.npo_chapter32_tax_3vl(329, **kw)) == 2_133_333                         # по ст. 329 незаданных фактов нет
    assert R.npo_chapter32_tax_3vl(331, 30_000_000, 14_000_000) is UNKNOWN              # основная функция: ValueError
    assert R.npo_chapter32_tax_3vl(331, 30_000_000, 14_000_000, disabled_status=False) == 3_200_000
    assert R.npo_chapter32_tax_3vl(331, 30_000_000, 14_000_000, disabled_status=True) is UNKNOWN
    assert R.npo_chapter32_tax_3vl(331, 30_000_000, 14_000_000, disabled_count=5, income_share_participation=0.95, disabled_status=True) == 1_600_000
    assert R.npo_chapter32_tax_3vl(331, 30_000_000, 14_000_000, status_args=(5, 100, 1, 10, None, True)) == 3_200_000
    assert R.npo_chapter32_tax_3vl(330, 14_000_000, 30_000_000) == 0.0                  # убыток: 0 при любом признаке
    assert R.npo_chapter32_tax_3vl(330, UNKNOWN, 14_000_000) is UNKNOWN
    with pytest.raises(ValueError):
        R.npo_chapter32_tax_3vl(332, 1.0, 1.0)


INF = float('inf')


def test_357_kpn_year_unknown_part30():
    """НК ст. 16 п. 2, ст. 357 п. 2 пп. 2), 5): строка 28 списка. KpnResult и книга убытков сравниваются напрямую (книга у каждого вызова своя)."""
    from dataclasses import astuple
    n = 0
    for activity, (cgd, ded), red in product(('agri_coop', 'other', 'agri'), ((100e6, 40e6), (40e6, 100e6), (50e6, 50e6)), (0.0, 70e6)):
        for land, bee in product((True, False, UNKNOWN, None), repeat=2):
            unk = [k for k, x in (('coop_has_land', land), ('coop_beekeeping', bee)) if x is UNKNOWN or x is None]
            given = {'coop_has_land': land, 'coop_beekeeping': bee}
            outs = set()
            for comp in product(TF, repeat=len(unk)):
                b = C.LossBook({2024: 5e6})
                r = C.kpn_year(cgd, ded, red, b, 2026, activity, **dict(given, **dict(zip(unk, comp))))
                outs.add((astuple(r), tuple(sorted(b.losses.items()))))
            b3 = C.LossBook({2024: 5e6})
            got = C.kpn_year_3vl(cgd, ded, red, b3, 2026, activity, coop_has_land=land, coop_beekeeping=bee)
            if len(outs) == 1:
                assert got is not UNKNOWN and (astuple(got), tuple(sorted(b3.losses.items()))) == next(iter(outs))
            else:
                assert got is UNKNOWN and b3.losses == {2024: 5e6}          # при «неизвестно» книга убытков не тронута
            n += 1
    assert n == 3 * 3 * 2 * 16
    assert C.kpn_year_3vl(100e6, 40e6, 0, C.LossBook(), activity='agri_coop') is UNKNOWN          # основная функция дала бы 3 600 000 (6%)
    assert C.kpn_year_3vl(100e6, 40e6, 0, C.LossBook(), activity='agri_coop', coop_has_land=True).kpn == pytest.approx(3_600_000)
    assert C.kpn_year_3vl(100e6, 40e6, 0, C.LossBook(), activity='agri_coop', coop_beekeeping=True).kpn == pytest.approx(3_600_000)
    assert C.kpn_year_3vl(100e6, 40e6, 0, C.LossBook(), activity='agri_coop', coop_has_land=False, coop_beekeeping=False).kpn == pytest.approx(12_000_000)
    assert C.kpn_year_3vl(100e6, 40e6, 0, C.LossBook(), activity='agri_coop', coop_has_land=False) is UNKNOWN
    assert C.kpn_year_3vl(100e6, 40e6, 0, C.LossBook()).kpn == pytest.approx(12_000_000)          # иная деятельность: признаки не нужны
    assert C.kpn_year_3vl(UNKNOWN, 40e6, 0, C.LossBook()) is UNKNOWN


def test_258_260_deduct_general_unknown_part30():
    """НК ст. 259 п. 2-5, ст. 258 п. 5, ст. 260 п. 1: строки 29-32 списка."""
    for kind in ('unrealized_turnover', 'other', 'adjustment', 'nondepreciable'):
        assert _check(G.vat_in_cost_kind_3vl, G.vat_in_cost_kind, {'kind': kind}, {'used_for_income': TF, 'depreciable': TF}) == 9
    assert G.vat_in_cost_kind_3vl('adjustment') is UNKNOWN                                         # основная функция дала бы 'deduction'
    assert G.vat_in_cost_kind_3vl('adjustment', depreciable=False) == 'initial_cost'
    assert G.vat_in_cost_kind_3vl('adjustment', used_for_income=False) is UNKNOWN                 # 'cost' или 'initial_cost'
    assert G.vat_in_cost_kind_3vl('other') == 'deduction'
    for paid, npp, reading, earlier in product((0.0, 50_000.0, 200_000.0), (0.0, 30_000.0), ('A', 'B'), ((), ((86_500.0, 20, 3932),))):
        _check(G.membership_fees_deduction_3vl, G.membership_fees_deduction,
               {'paid': paid, 'workers_avg': 20, 'reading': reading, 'earlier': earlier, 'paid_npp': npp}, {'nap_limit': (None, 0.0, 40_000.0, 1e9)})
    assert G.membership_fees_deduction_3vl(86_500, 20) is UNKNOWN                                  # основная функция дала бы 86 500 (предел пп. 1))
    assert G.membership_fees_deduction_3vl(86_500, 20, nap_limit=None) == 86_500                   # None: взносов НПП нет, как в основной функции
    assert G.membership_fees_deduction_3vl(86_500, 20, nap_limit=50_000) == 50_000
    assert G.membership_fees_deduction_3vl(0.0, 20) == 0.0
    assert G.membership_fees_deduction_3vl(UNKNOWN, 20) is UNKNOWN
    for amount in (0.0, 30_000.0):
        _check(G.per_diem_deduction_3vl, G.per_diem_deduction, {'amount_decided': amount}, {'documented': TF})
        for dis in (0.0, 20_000.0):
            _check(G.travel_deduction_3vl, G.travel_deduction, {'fare': amount, 'lodging': amount, 'per_diem': amount, 'disability_lodging': dis},
                   {'documented': TF, 'inpatient': TF})
    assert G.per_diem_deduction_3vl(30_000) is UNKNOWN and G.per_diem_deduction_3vl(30_000, False) == 0 and G.per_diem_deduction_3vl(0.0) == 0.0
    assert G.travel_deduction_3vl(100, 200, 30) is UNKNOWN                                         # основная функция дала бы 330
    assert G.travel_deduction_3vl(100, 200, 30, documented=True) == 330                            # расходов при нетрудоспособности нет: лечение не влияет
    assert G.travel_deduction_3vl(100, 200, 30, documented=True, disability_lodging=50) is UNKNOWN
    assert G.travel_deduction_3vl(100, 200, 30, documented=False, disability_lodging=50) == 0.0


def test_263_267_deduct_interest_unknown_part30():
    """НК ст. 263 п. 2-5, ст. 265 п. 1, ст. 266 п. 1, 4, ст. 267 п. 1, 3, 6, 7: строки 33-37 списка."""
    for bvg, eq, liab in product((0.0, 1e6), (-5.0, 2e6), (0.0, 1e6)):
        kw = {'a': 1e6, 'b': bvg, 'v': 0.0, 'g': 0.0, 'd': 1e6, 'equity_avg': eq, 'liabilities_avg': liab}
        _check(I.interest_limit_3vl, I.interest_limit, kw, {'financial': TF})
        for acc in (1e6, 9e6, 50e6):
            _check(I.interest_deduction_3vl, I.interest_deduction, dict(kw, accrued_total=acc), {'financial': TF})
    one = dict(a=1e6, b=1e6, v=1e6, g=1e6, d=1e6, equity_avg=1e6, liabilities_avg=1e6)
    assert I.interest_limit_3vl(**one) is UNKNOWN                                                  # 14 000 000 или 23 000 000
    assert I.interest_limit_3vl(**one, financial=False) == 14e6 and I.interest_limit_3vl(**one, financial=True) == 23e6
    assert I.interest_deduction_3vl(50e6, **one) is UNKNOWN and I.interest_deduction_3vl(10e6, **one) == 10e6   # начислено меньше обоих пределов
    assert I.interest_limit_3vl(1e6, 0, 0, 0, 1e6, 1e6, 1e6) == 2e6                                # сумм Б, В, Г нет: коэффициент не нужен
    for paid, vat in product((0.0, 1_200_000.0), (0.0, 1_200_000.0, 100_000.0)):
        _check(I.paid_obligation_deduction_3vl, I.paid_obligation_deduction, {'paid': paid, 'vat_correction_up': vat},
               {'previously_recognized_income': (None, 0.0, 1_000_000.0, 1e12)})
    assert I.paid_obligation_deduction_3vl(1_200_000) is UNKNOWN                                   # основная функция дала бы 1 200 000 (без предела)
    assert I.paid_obligation_deduction_3vl(1_200_000, previously_recognized_income=1_000_000) == 1_000_000
    assert I.paid_obligation_deduction_3vl(1_200_000, previously_recognized_income=None) == 1_200_000
    facts4 = {'documented': TF, 'recognized_doubtful': TF, 'sold_with_enterprise': TF, 'from_sales': TF}
    for kind, claim in product(('liquidation', 'court', 'bankruptcy'), (0.0, 1_160_000.0)):
        assert _check(I.written_off_claim_deduction_3vl, I.written_off_claim_deduction,
                      {'kind': kind, 'claim': claim, 'previously_recognized_income': 1_000_000.0}, facts4) == 81
    assert I.written_off_claim_deduction_3vl('liquidation', 1_160_000, 1_000_000) is UNKNOWN       # основная функция дала бы 1 000 000
    assert I.written_off_claim_deduction_3vl('liquidation', 1_160_000, 1_000_000, True, False, False, True) == 1_000_000
    assert I.written_off_claim_deduction_3vl('court', 1_160_000, 1_000_000, recognized_doubtful=True) == 0.0
    facts5 = {'documented': TF, 'bank_with_provisions': TF, 'debtor_kind': I.DEBTOR_KINDS_267, 'previously_recognized_income': (None, 0.0, 600_000.0, 1e12)}
    for role, years, acq in product((1, 2, 3, 4), (2.0, 3.0), (0.0, 400_000.0, 2_000_000.0)):
        for claim in (0.0, 1_000_000.0):
            _check(I.doubtful_claim_deduction_3vl, I.doubtful_claim_deduction,
                   {'role': role, 'claim': claim, 'years_elapsed': years, 'acquisition_cost': acq, 'penalties_income': 70_000.0}, facts5)
    assert I.doubtful_claim_deduction_3vl(1, 1_000_000, 3) is UNKNOWN                              # основная функция дала бы 1 000 000
    assert I.doubtful_claim_deduction_3vl(1, 1_000_000, 2.9) == 0.0                                # трёх лет не прошло
    assert I.doubtful_claim_deduction_3vl(1, 1_000_000, 3, debtor_kind='individual') == 0.0        # долг физического лица
    assert I.doubtful_claim_deduction_3vl(1, 1_000_000, 3, documented=True, bank_with_provisions=False, previously_recognized_income=600_000,
                                          debtor_kind='ip') == 600_000


def _pc(**kw):
    return tuple(sorted(O.preference_cancellation(**kw).items()))


def _pc3(**kw):
    r = O.preference_cancellation_3vl(**kw)
    return r if r is UNKNOWN else tuple(sorted(r.items()))


def test_272_286_deduct_other_unknown_part30():
    """НК ст. 272, ст. 273 п. 2-3, ст. 285 п. 1 и ст. 283 п. 6, ст. 286 пп. 3), 4), 8): строки 38-41 списка."""
    for paid, accrued in product((0.0, 100.0), (0.0, 80.0, 150.0)):
        _check(O.taxes_deduction_3vl, O.taxes_deduction, {'paid': paid, 'accrued': accrued}, {'kind': (None, 'property_tax') + O.TAX_NON_DEDUCTIBLE})
    assert O.taxes_deduction_3vl(100, 80) is UNKNOWN                                               # основная функция дала бы 80
    assert O.taxes_deduction_3vl(100, 80, None) == 80 and O.taxes_deduction_3vl(100, 80, 'windfall_tax') == 0 and O.taxes_deduction_3vl(0, 80) == 0
    f3 = {'in_fixed_assets_group': TF, 'capitalized_nondepreciable': TF, 'under_construction': TF}
    for amount in (0.0, 100.0):
        assert _check(O.subsequent_expense_deduction_3vl, O.subsequent_expense_deduction, {'amount': amount}, f3) == 27
    assert O.subsequent_expense_deduction_3vl(100) is UNKNOWN                                      # основная функция дала бы 100
    assert O.subsequent_expense_deduction_3vl(100, False, False, False) == 100 and O.subsequent_expense_deduction_3vl(100, under_construction=True) == 0
    for ded, cp in product(({}, {2026: 1_000_000.0, 2027: 500_000.0}), (3, 5)):
        _check(_pc3, _pc, {'deducted_by_period': ded, 'control_periods': cp},
               {'violation': TF, 'violation_year': (None, 2026, 2029, 2030, 2031, 2032, 2040, 2100), 'recognition_year': (None, 1990, 2020, 2026, 2027, 2035)})
    assert O.preference_cancellation_3vl({2026: 1_000_000}) is UNKNOWN                             # основная функция дала бы {2026: -1 000 000}
    assert O.preference_cancellation_3vl({2026: 1_000_000}, True, 2029, 2026) == {2026: -1_000_000}
    assert O.preference_cancellation_3vl({2026: 1_000_000}, True, 2030, 2026) == {}                # после контрольного периода
    assert O.preference_cancellation_3vl({2026: 1_000_000}, True, recognition_year=2026) is UNKNOWN
    assert O.preference_cancellation_3vl({2026: 1_000_000}, True, None, None) == {2026: -1_000_000}   # None: контрольный период не проверяется
    assert O.preference_cancellation_3vl({2026: 1_000_000}, False) == {} and O.preference_cancellation_3vl({}) == {}
    fn = {'limit': (None, 0.0, 300.0, 1e12), 'public_procurement': TF, 'reserve_per_268_301_323': TF}
    for kind, amount, year in product(O.NON_DEDUCTIBLE_KINDS, (0.0, 500.0), (2026, 2029)):
        _check(O.non_deductible_3vl, O.non_deductible, {'kind': kind, 'amount': amount, 'year': year}, fn)
    assert O.non_deductible_3vl('over_norm', 500) is UNKNOWN                                       # основная функция дала бы 500 (нормы нет)
    assert O.non_deductible_3vl('over_norm', 500, limit=300) == 200 and O.non_deductible_3vl('over_norm', 500, limit=None) == 500
    assert O.non_deductible_3vl('budget_penalty', 500) is UNKNOWN and O.non_deductible_3vl('budget_penalty', 500, public_procurement=True) == 0
    assert O.non_deductible_3vl('fictitious', 500) == 500                                          # факты по умолчанию в этом виде не участвуют


def test_337_286_deductions_unknown_part30():
    """НК ст. 337 п. 1 пп. 1), 2), ст. 286 пп. 13), 16): строки 42, 43 списка."""
    for actual, ti in product((0.0, 25_000.0, 35_000.0, 50_000.0), (0.0, 1_000_000.0)):
        assert _check(D.charity_reduction_3vl, D.charity_reduction, {'actual': actual, 'taxable_income': ti}, {'monitored': TF, 'horizontal_monitoring': TF}) == 9
    assert D.charity_reduction_3vl(1_000_000, 1_000_000) is UNKNOWN                                # 30 000 или 40 000
    assert D.charity_reduction_3vl(1_000_000, 1_000_000, monitored=False) == 40_000
    assert D.charity_reduction_3vl(1_000_000, 1_000_000, horizontal_monitoring=True) == 40_000
    assert D.charity_reduction_3vl(1_000_000, 1_000_000, True, False) == 30_000
    assert D.charity_reduction_3vl(25_000, 1_000_000) == 25_000                                    # меньше обоих пределов
    f3 = {'cash': TF, 'vat_payer_buyer': TF, 'vat_payer_seller': TF}
    for amount, regime, variant in product((1_000_000.0, 50_000_000.0), ('GEN', 'SIMPL', 'SE'), ('A', 'B')):
        assert _check(D.purchase_deduction_3vl, D.purchase_deduction, {'amount_wo_vat': amount, 'supplier_regime': regime, 'cash_variant': variant}, f3) == 27
    assert D.purchase_deduction_3vl(50_000_000, 'GEN') is UNKNOWN                                  # основная функция дала бы 50 000 000
    assert D.purchase_deduction_3vl(50_000_000, 'GEN', cash=False) == 50_000_000
    assert D.purchase_deduction_3vl(50_000_000, 'GEN', True, True, True) == pytest.approx(1000 * 4325 / 1.16)
    assert D.purchase_deduction_3vl(50_000_000, 'SIMPL') == 0.0 and D.purchase_deduction_3vl(1_000_000, 'GEN') == 1_000_000


def test_275_282_fixed_assets_unknown_part30():
    """НК ст. 282 п. 1-4, ст. 275 п. 1, ст. 276: строки 44-46 списка."""
    for balance, reading in product((0.0, 1_000_000.0, 2_000_000.0), ('A', 'B')):
        _check(F.small_balance_deduction_3vl, F.small_balance_deduction, {'balance': balance, 'reading_282': reading}, {'gratuitous': TF})
    assert F.small_balance_deduction_3vl(1_000_000) is UNKNOWN                                     # основная функция дала бы 1 000 000
    assert F.small_balance_deduction_3vl(1_000_000, gratuitous=False) == 1_000_000 and F.small_balance_deduction_3vl(1_000_000, reading_282='B') == 1_000_000
    assert F.small_balance_deduction_3vl(2_000_000) == 0.0                                         # не меньше 300 МРП
    f3 = {'gratuitous': TF, 'group': ('I', 'II', 'III', 'IV'), 'all_group_assets': TF}
    for balance in (-5.0, 0.0, 3_000_000.0):
        assert _check(F.deduct_remaining_on_disposal_3vl, F.deduct_remaining_on_disposal, {'balance_end_value': balance}, f3) == 3 * 5 * 3
    assert F.deduct_remaining_on_disposal_3vl(3_000_000, group='II', all_group_assets=True) is UNKNOWN   # основная функция дала бы 3 000 000
    assert F.deduct_remaining_on_disposal_3vl(3_000_000, False, 'II', True) == 3_000_000
    assert F.deduct_remaining_on_disposal_3vl(3_000_000, group='I') == 0.0 and F.deduct_remaining_on_disposal_3vl(3_000_000, gratuitous=True) == 0.0
    # is_fixed_asset: 15 признаков. Все наборы без неизвестных и с одним неизвестным (2^15 + 15 x 2^14 наборов), по каждому полный перебор доопределений
    names = F.FIXED_ASSET_FACTS
    table = {vals: F.is_fixed_asset(**dict(zip(names, vals))) for vals in product(TF, repeat=len(names))}
    n = 0
    for vals, out in table.items():
        if vals[0] and vals[1] and not any(vals[2:]):
            assert out is True
        n += 1
    assert n == 2 ** 15
    for vals in list(table)[::7]:                                                                  # заданные наборы: каждый седьмой из 32 768
        assert F.is_fixed_asset_3vl(**dict(zip(names, vals))) is table[vals]
    m = 0
    for i in range(len(names)):
        for rest in product(TF, repeat=len(names) - 1):
            a, b = rest[:i] + (True,) + rest[i:], rest[:i] + (False,) + rest[i:]
            if (hash(rest) + i) % 11:                                                              # каждый одиннадцатый набор с одним неизвестным
                continue
            got = F.is_fixed_asset_3vl(**dict(zip(names, rest[:i] + (UNKNOWN,) + rest[i:])))
            assert (got is table[a]) if table[a] is table[b] else (got is UNKNOWN)
            m += 1
    assert m > 15_000
    # наборы с несколькими неизвестными: три признака во всех сочетаниях значений и «неизвестно»; остальные заданы (400 выборок) или не заданы (2 выборки)
    import random
    rnd = random.Random(30)
    for k in range(402):
        some = rnd.sample(names, 3)
        others = {x: rnd.choice(TF) for x in names if x not in some} if k < 400 else {}
        for vals in product((True, False, UNKNOWN), repeat=3):
            given = dict(others, **{x: v for x, v in zip(some, vals) if v is not UNKNOWN})
            if others:
                free = [x for x in names if x not in given]
                outs = {table[tuple(dict(given, **dict(zip(free, comp)))[x] for x in names)] for comp in product(TF, repeat=len(free))}
            else:
                pos = [(names.index(x), v) for x, v in given.items()]
                outs = {out for full, out in table.items() if all(full[i] == v for i, v in pos)}
            got = F.is_fixed_asset_3vl(**dict(others, **dict(zip(some, vals))))
            assert (got is next(iter(outs))) if len(outs) == 1 else (got is UNKNOWN)
    assert F.is_fixed_asset_3vl() is UNKNOWN                                                       # основная функция дала бы True
    assert F.is_fixed_asset_3vl(fully_deducted_before=True) is False                               # ст. 276: False при любом остальном
    assert F.is_fixed_asset_3vl(accounted_as_ppe_investment_intangible_biological=True, used_for_income=True) is UNKNOWN
    assert F.is_fixed_asset_3vl(**dict(zip(names, (True, True) + (False,) * 13))) is True
    with pytest.raises(TypeError):
        F.is_fixed_asset_3vl(no_such_fact=True)
