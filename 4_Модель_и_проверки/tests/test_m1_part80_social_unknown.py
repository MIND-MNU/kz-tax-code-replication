"""М-1 часть 80 (исполнитель 3), обязательный список аудитора 5, остаток social: строки 16 (employer_cost), 17 (ip_opv_base_annual),
21 (osms_exempt), 23 (so_payment_base). Полный перебор: каждый факт принимает свои значения и «неизвестно»; исход _3vl известен тогда и только
тогда, когда исходная функция даёт одно значение при всех доопределениях, и совпадает с ним."""
from itertools import product

from nk.core.tri import UNKNOWN
from nk.ipn.params import Params
from nk.social import contrib as C
from nk.social import rules as S

TF = (True, False)
P = Params()


def _same(a, b):
    return (a is UNKNOWN and b is UNKNOWN) or (a is not UNKNOWN and b is not UNKNOWN and a == b)


def test_employer_cost_3vl():
    # НК ст. 556 п. 3, ст. 557 п. 1: минимум объекта 14 МРП не действует в месяце приёма или увольнения
    n = 0
    for gross in (0, 1, 10_000, 30_000, 60_550, 67_000, 67_500, 68_000, 85_000, 200_000, 1_000_000, 5_000_000):
        yes, no = C.employer_cost(gross, P, True), C.employer_cost(gross, P, False)
        for v in (True, False, None, UNKNOWN):
            got = C.employer_cost_3vl(gross, P, v)
            assert (got.opvr, got.so, got.osms) == (no.opvr, no.so, no.osms) == (yes.opvr, yes.so, yes.osms)
            if v is True or v is False:
                ref = yes if v else no
                assert got.sn == ref.sn and got.total == ref.total and got.rate == ref.rate
            elif yes.sn == no.sn:
                assert got.sn == no.sn and got.total == no.total and got.rate == no.rate
            else:
                assert got.sn is UNKNOWN and got.total is UNKNOWN and got.rate is UNKNOWN
            n += 1
    assert n == 48
    # проба из списка: оклад 30 000: 3 633 или 1 584
    assert round(C.employer_cost(30_000).sn) == 3_633 and round(C.employer_cost(30_000, P, True).sn) == 1_584
    assert C.employer_cost_3vl(30_000).sn is UNKNOWN and C.employer_cost_3vl(30_000).total is UNKNOWN
    assert C.employer_cost_3vl(200_000).total == C.employer_cost(200_000).total


def test_ip_opv_base_annual_3vl():
    # Соцкодекс ст. 249 п. 1 пп. 2) ч. 4: право платить ОПВ с 1 МЗП
    grids = [([1_000_000] * 12, 3_600_000), ([50_000] * 12, 600_000), ([50_000] * 12, 10_000_000), ([200_000] * 12, 2_400_000),
             ([200_000] * 12, 1_000_000), ([85_000] * 12, 1_020_000), ([0] * 12, 0), ([84_999, 85_000, 85_001], 10_000_000), ([300_000] * 6, 900_001)]
    n = 0
    for declared, year in grids:
        yes, no = C.ip_opv_base_annual(declared, year, P, True), C.ip_opv_base_annual(declared, year, P, False)
        for v in (True, False, None, UNKNOWN):
            got = C.ip_opv_base_annual_3vl(declared, year, P, v)
            assert len(got) == len(declared)
            for g, a, b in zip(got, yes, no):
                if v is True:
                    assert g == a
                elif v is False:
                    assert g == b
                elif a == b:
                    assert g == a
                else:
                    assert g is UNKNOWN
            n += 1
    assert n == 36
    # проба из списка: 12 x 1 000 000, доход для налогообложения 3 600 000
    got = C.ip_opv_base_annual_3vl([1_000_000] * 12, 3_600_000)
    assert got[:4] == [1_000_000, 1_000_000, 1_000_000, 600_000] and all(x is UNKNOWN for x in got[4:])
    assert C.ip_opv_base_annual([1_000_000] * 12, 3_600_000, P, True)[4] == 85_000 and C.ip_opv_base_annual([1_000_000] * 12, 3_600_000)[4] == 0


def test_osms_exempt_3vl():
    # закон об ОСМС ст. 28 п. 7, ст. 27 п. 3
    cats = ('military', 'special_services', 'law_enforcement', 'civil_protection', 'state_paid_category', 'other')
    subs = (None,) + S.ART26_SUBPOINTS
    n = 0
    for cat, side in product(cats, ('employee', 'employer')):
        for sub, order in product(subs + (UNKNOWN,), TF + (UNKNOWN, None)):
            outs = {S.osms_exempt(cat, side, s, o) for s in (subs if sub is UNKNOWN else (sub,))
                    for o in (TF if order is UNKNOWN or order is None else (order,))}
            got = S.osms_exempt_3vl(cat, side, sub, order)
            if len(outs) == 1:
                assert got is not UNKNOWN and got == next(iter(outs)), (cat, side, sub, order)
            else:
                assert got is UNKNOWN, (cat, side, sub, order)
            n += 1
    assert n == 6 * 2 * 16 * 4     # было 17: подпункты 1)-15); по норме действующих 14 (пп. 2), 14) исключены, есть 6-1)), ОСМС ст. 26 п. 1
    assert S.osms_exempt_3vl('military') is UNKNOWN                       # приказ о занятиях не задан
    assert S.osms_exempt_3vl('military', reserve_training_order=False) is True
    # было True; по норме работник с доходом по пп. 3), 4), 6), 6-1), 10), 15) не освобождён (ОСМС ст. 26 п. 1 последняя часть)
    assert S.osms_exempt_3vl('state_paid_category', 'employee') is UNKNOWN
    assert S.osms_exempt_3vl('state_paid_category', 'employer') is UNKNOWN  # работодатель: только пп. 1), 5), 7), 11), 12), 13)
    assert S.osms_exempt_3vl('state_paid_category', 'employer', 5) is True
    assert S.osms_exempt_3vl('state_paid_category', 'employer', None) is False   # None: подпункта ст. 26 п. 1 нет, это не «неизвестно»
    assert S.osms_exempt_3vl('civil_protection', 'employer') is True


def test_so_payment_base_3vl():
    # Соцкодекс ст. 245 п. 7
    cats = ('worker', 'unified_payment', 'self_employed', 'helper')
    n = 0
    for amount in (0.0, 1_000_000.0):
        for nit, cat, helper in product(TF + (UNKNOWN,), cats + (UNKNOWN,), TF + (UNKNOWN,)):
            outs = {S.so_payment_base(amount, a, c, h) for a in (TF if nit is UNKNOWN else (nit,))
                    for c in (cats if cat is UNKNOWN else (cat,)) for h in (TF if helper is UNKNOWN else (helper,))}
            got = S.so_payment_base_3vl(amount, nit, cat, helper)
            if len(outs) == 1:
                assert got is not UNKNOWN and got == next(iter(outs)), (amount, nit, cat, helper)
            else:
                assert got is UNKNOWN, (amount, nit, cat, helper)
            n += 1
    assert n == 2 * 3 * 5 * 3
    # проба из списка: 1 000 000, не доход для налогообложения: worker 0, unified_payment 1 000 000
    assert S.so_payment_base(1_000_000, True, 'worker') == 0 and S.so_payment_base(1_000_000, True, 'unified_payment') == 1_000_000
    assert S.so_payment_base_3vl(1_000_000, True) is UNKNOWN                 # категория не задана
    assert S.so_payment_base_3vl(1_000_000, False) == 1_000_000              # доход для налогообложения: вся сумма при любой категории
    assert S.so_payment_base_3vl(1_000_000, True, 'helper') is UNKNOWN       # признак помощника лица с инвалидностью 1 группы не задан
    assert S.so_payment_base_3vl(1_000_000, True, 'helper', True) == 1_000_000
    assert S.so_payment_base_3vl(1_000_000, None, 'self_employed') == 1_000_000
    assert S.so_payment_base_3vl(0, None, None, None) == 0
