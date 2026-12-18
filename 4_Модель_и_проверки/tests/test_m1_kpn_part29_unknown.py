"""М-1 часть 29 и Е4-16 п. 8, 9: «неизвестно» в убытках КПН (НК ст. 339, 344), КПН у источника (ст. 351, 354), уменьшении налогооблагаемого дохода
и льготах НКО (ст. 329, 331, 337), освобождениях от социальных платежей (Соцкодекс ст. 243, 248)."""
from datetime import date
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.kpn import losses as L, reduction_337 as R, source as S
from nk.social import rules as SR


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


def test_339_344_losses_unknown_part29():
    assert L.business_loss_3vl(-5_000_000, bank_subsidiary=False) == 5_000_000
    assert L.business_loss_3vl(-5_000_000, bank_subsidiary=True) == 0.0
    assert L.business_loss_3vl(-5_000_000) is UNKNOWN                 # основная функция дала бы 5 000 000
    assert L.business_loss_3vl(1_000_000) == 0.0                      # убытка нет при любом ответе
    assert L.business_loss_3vl(None, bank_subsidiary=False) is UNKNOWN
    for v in (-1.0, 0.0, 7.0):
        _check(L.business_loss_3vl, L.business_loss, {'taxable_formula_value': v}, {'bank_subsidiary': TF})
    own, other = {2024: 10.0}, {2025: 50_000_000.0}
    assert L.merge_on_reorganization_3vl(own, other, government_decision=False) == {2024: 10.0}
    assert L.merge_on_reorganization_3vl(own, other, government_decision=True) == {2024: 10.0, 2025: 50_000_000.0}
    assert L.merge_on_reorganization_3vl(own, other) is UNKNOWN       # основная функция дала бы только свои убытки
    assert L.merge_on_reorganization_3vl(own, {}) == {2024: 10.0}     # передавать нечего
    assert L.merge_on_reorganization_3vl(own, {2025: 0.0}, government_decision=UNKNOWN) == {2024: 10.0}
    assert L.carry_years_3vl('business') == 10 and L.carry_years_3vl('derivative', large=UNKNOWN) == 10
    assert L.carry_years_3vl('astana_hub_ip') is UNKNOWN              # LossLedger без признака дал бы 3 года
    assert L.carry_years_3vl('astana_hub_ip', large=True) == 5 and L.carry_years_3vl('astana_hub_ip', large=False) == 3
    assert L.carry_years_3vl('astana_hub_ip', large=False, limitation_start='B') == 4


def test_351_354_source_unknown_part29():
    assert S.source_tax_3vl('remuneration', 1_000_000, exemption=0) == pytest.approx(150_000)
    assert S.source_tax_3vl('remuneration', 1_000_000) is UNKNOWN     # основная функция дала бы 150 000
    assert S.source_tax_3vl('remuneration', 0) == 0.0
    assert S.source_tax_3vl('winnings', None, exemption=0) is UNKNOWN
    assert S.source_tax_3vl('remuneration', 10_000_000, exemption=16, year=2028) == 0.0          # пп. 16) действует при любом ответе об «Астана Хаб»
    assert S.source_tax_3vl('remuneration', 10_000_000, exemption=16, year=2029) is UNKNOWN      # абзац третий до 01.01.2029
    assert S.source_tax_3vl('remuneration', 10_000_000, exemption=16, year=2029, hub_participant=True) == pytest.approx(1_500_000)
    assert S.source_tax_3vl('remuneration', 10_000_000, exemption=5, year=2029) == 0.0           # участие в «Астана Хаб» для пп. 5) не нужно
    with pytest.raises(ValueError):
        S.source_tax_3vl('dividends', 1.0, exemption=0)
    for ex, year in product((0, 5, 16, 19), (2026, 2027, 2029)):
        _check(S.source_tax_3vl, S.source_tax, {'kind': 'remuneration', 'amount': 1_000.0, 'exemption': ex, 'year': year}, {'hub_participant': TF})
    for w in (0.0, 500.0):
        _check(S.depository_receipts_refund_3vl, S.depository_receipts_refund, {'withheld': w}, {'resident_docs': TF, 'within_limitation': TF})
    assert S.depository_receipts_refund_3vl(500.0, True) is UNKNOWN   # основная функция дала бы 500
    assert S.depository_receipts_refund_3vl(500.0, False) == 0.0
    assert S.depository_receipts_refund_3vl(None, True, True) is UNKNOWN


def test_337_reductions_unknown_part29():
    assert R.charity_3vl(5_000_000, 100_000_000) is UNKNOWN           # 3 000 000 или 4 000 000; основная функция дала бы 4 000 000
    assert R.charity_3vl(2_000_000, 100_000_000) == 2_000_000         # ниже обоих пределов
    assert R.charity_3vl(5_000_000, 100_000_000, monitored=False) == 4_000_000
    assert R.charity_3vl(5_000_000, 100_000_000, monitored=True, horizontal_monitoring=False) == 3_000_000
    assert R.charity_3vl(None, 1.0) is UNKNOWN
    for a in (0.0, 2.0, 3.5, 5.0):
        _check(R.charity_3vl, R.charity, {'actual': a, 'taxable_income': 100.0}, {'monitored': TF, 'horizontal_monitoring': TF})
    assert R.training_reduction_3vl(1_000_000, first_time=True, in_social_registry=True, status_months=12) == 120 * 4325
    assert R.training_reduction_3vl(1_000_000, first_time=True, in_social_registry=True, status_months=6) == 60 * 4325
    assert R.training_reduction_3vl(1_000_000) is UNKNOWN             # основная функция дала бы 519 000
    assert R.training_reduction_3vl(1_000_000, in_social_registry=False) == 0.0
    assert R.training_reduction_3vl(0.0) == 0.0
    for c in (0.0, 100_000.0, 1_000_000.0):
        _check(R.training_reduction_3vl, R.training_reduction, {'costs_per_worker': c},
               {'first_time': TF, 'in_social_registry': TF, 'status_months': (0, 6, 12)})

    def adapt(kw):
        return dict(kw, gov_emission=None if kw['gov_emission'] == 'none' else kw['gov_emission'])
    facts = {'hold_years': (0.0, 4.0), 'issuer_subsoil': TF, 'subsoil_share': (0.0, 1.0), 'listed_open_trading': TF,
             'gov_emission': ('none', 'mof', 'other'), 'until_2031': TF}
    total = 0
    for kind, year in product(('listed', 'listed_remuneration', 'holding_remuneration', 'agency', 'shares', 'debt'), (2026, 2031)):
        total += _check(R.securities_gain_reduction_3vl, R.securities_gain_reduction, {'gain': 1_000_000.0, 'kind': kind, 'year': year}, facts, adapt)
    assert total == 12 * 3 ** 5 * 4
    assert R.securities_gain_reduction_3vl(1_000_000, 'shares') is UNKNOWN                       # основная функция дала бы 0 (срок владения 0)
    assert R.securities_gain_reduction_3vl(1_000_000, 'shares', hold_years=4, issuer_subsoil=False, subsoil_share=0.2) == 1_000_000
    assert R.securities_gain_reduction_3vl(1_000_000, 'shares', hold_years=3) == 0.0             # ровно три года: «более трёх лет» не выполнено
    assert R.securities_gain_reduction_3vl(1_000_000, 'agency') == 1_000_000
    assert R.securities_gain_reduction_3vl(1_000_000, 'listed', listed_open_trading=True) is UNKNOWN   # вид эмиссии не установлен
    assert R.securities_gain_reduction_3vl(1_000_000, 'listed', listed_open_trading=True, gov_emission='mof') == 500_000
    assert R.securities_gain_reduction_3vl(1_000_000, 'listed', listed_open_trading=True, gov_emission='none') == 1_000_000
    assert R.securities_gain_reduction_3vl(0.0, 'debt') == 0.0
    with pytest.raises(ValueError):
        R.securities_gain_reduction_3vl(1.0, 'bonds')


def test_329_331_npo_unknown_part29_e4_16():
    assert R.nonprofit_income_split_3vl(30_000_000, 10_000_000, True, True, True, 'fund') == (20_000_000, pytest.approx(2 / 3))
    assert R.nonprofit_income_split_3vl(30_000_000, 10_000_000) is UNKNOWN                       # основная функция исключила бы 10 000 000
    assert R.nonprofit_income_split_3vl(30_000_000, 10_000_000, no_distribution=False) == (30_000_000, 1.0)
    assert R.nonprofit_income_split_3vl(30_000_000, 10_000_000, True, True, True, 'institution') == (30_000_000, 1.0)
    assert R.nonprofit_income_split_3vl(30_000_000, 0.0) == (30_000_000, 1.0)
    for ex in (0.0, 10.0):
        _check(R.nonprofit_income_split_3vl, R.nonprofit_income_split, {'total_income': 30.0, 'excluded': ex},
               {'public_interest': TF, 'no_profit_purpose': TF, 'no_distribution': TF, 'form': ('fund', 'consumer_coop')})
    facts = {'disabled_count': (2, 5, 10), 'income_share_participation': (0.5, 0.95), 'double_employment': TF, 'income_used_for_activity': TF,
             'sez_participant': TF, 'invest_holder': TF, 'hub_participant': TF}
    assert _check(R.disabled_org_kpn_reduction_3vl, R.disabled_org_kpn_reduction, {'computed_kpn': 1_000_000.0}, facts) == 4 * 3 * 3 ** 5
    full = dict(double_employment=False, income_used_for_activity=True, sez_participant=False, invest_holder=False, hub_participant=False)
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 5, 0.95, **full) == 500_000
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 12, 0.95, **full) == 1_000_000
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 5, 0.95) is UNKNOWN                       # основная функция дала бы 500 000
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 5, 0.95, income_used_for_activity=False) == 0.0
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 5, 0.95, double_employment=True) == 0.0
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, invest_holder=True) == 0.0
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 2) == 0.0                                 # меньше трёх работников: 0 при любом остальном
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 5, 0.95, double_employment=False, income_used_for_activity=True, invest_holder=False) == 500_000
    assert R.disabled_org_kpn_reduction_3vl(1_000_000, 12, 0.95, double_employment=False, income_used_for_activity=True, invest_holder=False) is UNKNOWN
    assert R.disabled_org_kpn_reduction_3vl(0.0) == 0.0
    assert R.disabled_org_kpn_reduction_3vl(UNKNOWN, 5, 0.95, **full) is UNKNOWN


def test_243_248_social_unknown_e4_16():
    facts = {'foreigner': TF, 'permanent_resident': TF, 'kandas': TF, 'kfh_member': TF, 'radiation_zone': TF, 'children5': TF}
    for age, sex, reading in product((17.0, 47.0, 55.0, 64.0), ('m', 'f'), ('A', 'B')):
        _check(SR.so_subject_3vl, SR.so_subject, {'category': 'worker', 'age': age, 'sex': sex, 'reading': reading}, facts)
    assert SR.so_subject_3vl('worker', 40.0, 'm') is UNKNOWN          # основная функция дала бы True
    assert SR.so_subject_3vl('worker', 40.0, 'm', foreigner=False, kfh_member=False) is True
    assert SR.so_subject_3vl('worker', 40.0, 'm', foreigner=True, permanent_resident=False, kandas=False) is False
    assert SR.so_subject_3vl('worker', 64.0, 'm') is False            # пенсионный возраст: не подлежит при любом ответе
    assert SR.so_subject_3vl('worker', 55.0, 'f', reading='B', foreigner=False, kfh_member=False) is UNKNOWN
    for age in (40.0, 63.0):
        _check(SR.opv_exempt_3vl, SR.opv_exempt, {'age': age, 'sex': 'm'},
               {'disability12_indefinite': TF, 'military': TF, 'service_pension': TF, 'conscript': TF, 'disabled_opts_in': TF})
        for birth in (date(1974, 12, 31), date(1975, 1, 1)):
            _check(SR.opvr_exempt_3vl, SR.opvr_exempt, {'age': age, 'sex': 'm', 'birth': birth},
                   {'disability12_indefinite': TF, 'military': TF, 'service_pension': TF, 'conscript': TF, 'judge_pension': TF})
    assert SR.opv_exempt_3vl(40.0, 'm') is UNKNOWN                    # основная функция дала бы False
    assert SR.opv_exempt_3vl(40.0, 'm', service_pension=True) is True
    assert SR.opv_exempt_3vl(63.0, 'm') is True
    assert SR.opv_exempt_3vl(40.0, 'm', disability12_indefinite=False, military=False, service_pension=False) is False
    assert SR.opv_exempt_3vl(40.0, 'm', disability12_indefinite=True, military=False, service_pension=False) is UNKNOWN   # заявление об уплате ОПВ не установлено
    assert SR.opvr_exempt_3vl(40.0, 'm', date(1986, 1, 1)) is UNKNOWN
    assert SR.opvr_exempt_3vl(52.0, 'm', date(1974, 6, 1)) is True
    assert SR.opvr_exempt_3vl(40.0, 'm', date(1986, 1, 1), disability12_indefinite=False, military=False, service_pension=False, judge_pension=False) is False
