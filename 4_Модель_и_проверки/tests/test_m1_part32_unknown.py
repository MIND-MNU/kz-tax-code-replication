"""М-1 часть 32 (исполнитель 3), обязательный список аудитора 5, строки 14, 15, 18, 19, 20, 22, 24-27: варианты _3vl в nk/regimes/rules.py,
nk/social/rules.py, nk/social/sn.py. Полный перебор: каждый факт принимает свои значения и «неизвестно»; исход _3vl известен тогда и только тогда,
когда исходная функция даёт одно значение при всех доопределениях, и совпадает с ним."""
from datetime import date
from itertools import product

from nk.core.tri import UNKNOWN
from nk.regimes import rules as R
from nk.social import rules as S
from nk.social import sn as N

TF = (True, False)


def _check(fn, fn3, fixed_grid, facts):
    names = list(facts)
    n = 0
    for fixed in fixed_grid:
        for vals in product(*[facts[k] + (UNKNOWN,) for k in names]):
            outs = []
            for comp in product(*[(facts[k] if v is UNKNOWN else (v,)) for k, v in zip(names, vals)]):
                o = fn(*fixed, **dict(zip(names, comp)))
                if o not in outs:
                    outs.append(o)
            got = fn3(*fixed, **dict(zip(names, vals)))
            if len(outs) == 1:
                assert got is not UNKNOWN and got == outs[0], (fn.__name__, fixed, vals)
            else:
                assert got is UNKNOWN, (fn.__name__, fixed, vals)
            n += 1
    return n


def test_regimes_part32():
    # НК ст. 720 п. 4, ст. 721 п. 4: 25 или 15 число
    months = [(date(2026, m, 28),) for m in range(1, 13)]
    assert _check(R.self_employed_deadlines, R.self_employed_deadlines_3vl, months, {'platform_agent': TF}) == 36
    assert R.self_employed_deadlines_3vl(date(2026, 6, 15)) is UNKNOWN
    assert R.self_employed_deadlines_3vl(date(2026, 6, 15), True) == date(2026, 7, 15)
    assert R.self_employed_deadlines_3vl(date(2026, 12, 31), False) == date(2027, 1, 25)
    # НК ст. 724 п. 3, Р-8
    grid = [(1_000_000.0, 100_000.0), (1_000_000.0, 0.0), (0.0, 50_000.0)]
    assert _check(R.commission_agent_income, R.commission_agent_income_3vl, grid, {'fee_included': TF}) == 9
    assert R.commission_agent_income_3vl(1_000_000, 100_000) is UNKNOWN and R.commission_agent_income_3vl(1_000_000, 0) == 1_000_000


def test_social_rules_part32():
    # Соцкодекс ст. 248 п. 5
    grid = [(a, s, y) for a in (45.0, 60.9, 61.0, 62.9, 63.0) for s in ('m', 'f') for y in (2026, 2031)]
    assert _check(S.oppv_exempt, S.oppv_exempt_3vl, grid, {'military': TF, 'service_pension': TF, 'conscript': TF}) == 20 * 27
    assert S.oppv_exempt_3vl(45, 'm') is UNKNOWN and S.oppv_exempt_3vl(63, 'm') is True
    assert S.oppv_exempt_3vl(45, 'm', military=False, service_pension=False) is False       # срочная служба без статуса военного не нужна
    # Соцкодекс ст. 250 п. 1-2
    for limits in ('A', 'B'):
        fn = lambda income, harmful_work, age_exempt, _l=limits: S.oppv(income, harmful_work, age_exempt, limits=_l)
        fn3 = lambda income, harmful_work, age_exempt, _l=limits: S.oppv_3vl(income, harmful_work, age_exempt, limits=_l)
        assert _check(fn, fn3, [(0.0,), (40_000.0,), (1_000_000.0,), (5_000_000.0,)], {'harmful_work': TF, 'age_exempt': TF}) == 36
    assert S.oppv_3vl(1_000_000, True) is UNKNOWN and S.oppv_3vl(1_000_000, True, False) == 50_000
    assert S.oppv_3vl(1_000_000, False) == 0.0 and S.oppv_3vl(1_000_000, None, True) == 0.0
    # закон об ОСМС ст. 28 п. 3, 5, 6
    assert _check(lambda suspended: S.osms_ip(suspended=suspended), lambda suspended: S.osms_ip_3vl(suspended=suspended), [()], {'suspended': TF}) == 3
    assert S.osms_ip_3vl() is UNKNOWN and S.osms_ip_3vl(suspended=True) == 4250
    # закон об ОСМС ст. 14 п. 2
    assert _check(S.osms_payer_foreigner, S.osms_payer_foreigner_3vl, [()], {'permanent_resident': TF, 'kandas': TF}) == 9
    assert S.osms_payer_foreigner_3vl(False) is UNKNOWN and S.osms_payer_foreigner_3vl(True) is True and S.osms_payer_foreigner_3vl(None, True) is True


def test_social_tax_part32():
    # НК ст. 555 п. 1-2, Р-24
    grid = [(k, r) for k in sorted(N.PAYERS | N.NOT_PAYERS) for r in ('A', 'B')]
    assert _check(N.is_payer, N.is_payer_3vl, grid, {'activity_in_regime': TF, 'activity_regime': ('general', 'simplified')}) == len(grid) * 9
    assert N.is_payer_3vl('farm_regime', 'B') is UNKNOWN and N.is_payer_3vl('farm_regime', 'A') is False
    assert N.is_payer_3vl('farm_regime', 'B', activity_in_regime=True) is False and N.is_payer_3vl('ip', 'B') is True
    # НК ст. 556 п. 3: минимум 14 МРП кроме месяца найма или увольнения
    for mo in ('A', 'B'):
        fn = lambda g, o, v, hire_or_dismiss_month, _m=mo: N.object_employer(g, o, v, hire_or_dismiss_month=hire_or_dismiss_month, min_object=_m)
        fn3 = lambda g, o, v, hire_or_dismiss_month, _m=mo: N.object_employer_3vl(g, o, v, hire_or_dismiss_month=hire_or_dismiss_month, min_object=_m)
        grid = [(0.0, 0.0, 0.0), (30_000.0, 3_000.0, 600.0), (60_550.0, 6_055.0, 1_211.0), (70_000.0, 7_000.0, 1_400.0), (400_000.0, 40_000.0, 8_000.0)]
        assert _check(fn, fn3, grid, {'hire_or_dismiss_month': TF}) == 15
    assert N.object_employer_3vl(30_000, 3_000, 600) is UNKNOWN
    assert N.object_employer_3vl(30_000, 3_000, 600, hire_or_dismiss_month=False) == 60_550 and N.object_employer_3vl(30_000, 3_000, 600, hire_or_dismiss_month=True) == 26_400
    assert N.object_employer_3vl(400_000, 40_000, 8_000) == 352_000
    # НК ст. 557 п. 1-2, ст. 558 п. 1
    assert _check(N.sn_employer, N.sn_employer_3vl, [(0.0,), (1_000_000.0,)], {'agri': TF}) == 6
    assert N.sn_employer_3vl(1_000_000) is UNKNOWN and N.sn_employer_3vl(0) == 0 and N.sn_employer_3vl(1_000_000, True) == 18_000
    # НК ст. 556 п. 4, ст. 557 п. 3-4, ст. 558 п. 2
    assert _check(N.sn_ip, N.sn_ip_3vl, [(0,), (1,), (3,)], {'self_has_income': TF, 'farm_agri': TF, 'suspended': TF}) == 81
    assert N.sn_ip_3vl(0) is UNKNOWN and N.sn_ip_3vl(0, suspended=True) == 0 and N.sn_ip_3vl(0, self_has_income=False) == 0
    assert N.sn_ip_3vl(0, True, False, False) == 8650
