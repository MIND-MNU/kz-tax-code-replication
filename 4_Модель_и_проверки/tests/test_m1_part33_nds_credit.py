"""М-1 часть 33 (исполнитель 5): варианты «неизвестно» для зачёта НДС и облагаемого импорта, НК ст. 451, 480 п. 2, 485 п. 1, 489 п. 3, 490
(nk/nds/credit.py, credit_methods.py, payers.py), № 66-69, 71, 81 обязательного списка аудитора 5."""
import itertools

from nk.core.tri import UNKNOWN

U = [True, False, UNKNOWN]


def dom(v):
    return [True, False] if v is UNKNOWN else [v]


def check(got, outs):
    assert (got is UNKNOWN) == (len(outs) > 1) and (got is UNKNOWN or outs == {got})


def test_m1_part32_examples():
    from nk.nds.credit import business_trip_credit, business_trip_credit_3vl
    from nk.nds.credit_methods import (additional_credit_eligible, additional_credit_eligible_3vl, doubtful_reduction, doubtful_reduction_3vl,
                                       processing_activity_eligible_3vl, unfinished_construction_credit_3vl)
    from nk.nds.payers import taxable_import, taxable_import_3vl
    assert business_trip_credit(1_000_000, True, True) == 1_000_000 and business_trip_credit_3vl(1_000_000, True, True) is UNKNOWN   # регистрация покупателя не задана
    assert business_trip_credit_3vl(1_000_000, True, True, False) == 0 and business_trip_credit_3vl(0, True) == 0
    assert doubtful_reduction(1_000_000, 0.5) == 500_000 and doubtful_reduction_3vl(1_000_000, 0.5) is UNKNOWN
    assert doubtful_reduction_3vl(1_000_000, 0.5, True) == 0 and doubtful_reduction_3vl(1_000_000, 0) == 0
    assert unfinished_construction_credit_3vl(1_000_000) is UNKNOWN and unfinished_construction_credit_3vl(1_000_000, False) == 1_000_000
    assert unfinished_construction_credit_3vl(1_000_000, None, 2_000_000, 50, 100) == 1_000_000                                       # пп. 1) и пп. 2) дают одну сумму
    assert additional_credit_eligible('agri_cooperative') is True and additional_credit_eligible_3vl('agri_cooperative') is UNKNOWN
    assert additional_credit_eligible_3vl('processor_legal_entity', False, True) is True                                               # нерезидент и земля к переработчику не относятся
    assert additional_credit_eligible_3vl('agri_producer', excise_goods=True) is False
    assert processing_activity_eligible_3vl('meat') is UNKNOWN and processing_activity_eligible_3vl('meat', False) is True
    assert processing_activity_eligible_3vl('chocolate_confectionery', False) is UNKNOWN
    assert taxable_import(True) is True and taxable_import_3vl(True) is UNKNOWN and taxable_import_3vl(True, exempt=True) is False


def test_m1_part32_full_enumeration():
    """Полный перебор: при всех заданных фактах совпадает со старой функцией; известный исход устойчив ко всем доопределениям; UNKNOWN только при разных исходах."""
    from nk.nds import credit as C, credit_methods as M, payers as P
    n = 0
    for vat in (0.0, 1_000_000.0):
        for vals in itertools.product(U, repeat=3):
            check(C.business_trip_credit_3vl(vat, *vals), {C.business_trip_credit(vat, *c) for c in itertools.product(*map(dom, vals))})
            n += 1
    for vat, share in itertools.product((0.0, 1_000_000.0), (0.0, 0.5, 1.0)):
        for v in U:
            check(M.doubtful_reduction_3vl(vat, share, v), {M.doubtful_reduction(vat, share, c) for c in dom(v)})
            n += 1
    for cr, sep, part in itertools.product((0.0, 1_000_000.0), (0.0, 2_000_000.0), (0.0, 50.0, 100.0)):
        for v in U:
            check(M.unfinished_construction_credit_3vl(cr, v, sep, part, 100.0), {M.unfinished_construction_credit(cr, c, sep, part, 100.0) for c in dom(v)})
            n += 1
    for person in sorted(M.ADDITIONAL_CREDIT_PERSONS):
        for vals in itertools.product(U, repeat=5):
            check(M.additional_credit_eligible_3vl(person, *vals), {M.additional_credit_eligible(person, *c) for c in itertools.product(*map(dom, vals))})
            n += 1
    for act in sorted(M.PROCESSING_ACTIVITIES):
        for vals in itertools.product(U, repeat=2):
            check(M.processing_activity_eligible_3vl(act, *vals), {M.processing_activity_eligible(act, *c) for c in itertools.product(*map(dom, vals))})
            n += 1
    for vals in itertools.product(U, repeat=3):
        check(P.taxable_import_3vl(*vals), {P.taxable_import(*c) for c in itertools.product(*map(dom, vals))})
        n += 1
    assert n > 900, n
