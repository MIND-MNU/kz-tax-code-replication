"""Z3: покрытие режимов условиями применения. Субъект: тип (0 физлицо не ИП, 1 ИП, 2 юрлицо), доход за месяц m, за год Y, работники e.
Режимы: самозанятый (НК ст. 718 п. 2: не ИП, без работников, m <= 300 МРП), упрощёнка (ст. 723 п. 1: ИП или юрлицо, Y <= 600 000 МРП),
КФХ (ст. 728, здесь как признак), общеустановленный (ИП или юрлицо). Ищем субъектов, к которым не применим ни один режим, и пересечения."""
from z3 import Int, Solver, And, Or, Not, Implies, sat, unsat

MRP = 4325


def vars_():
    return Int('typ'), Int('m'), Int('Y'), Int('e')


def preds(typ, m, Y, e):
    se = And(typ == 0, e == 0, m <= 300 * MRP)
    simpl = And(Or(typ == 1, typ == 2), Y <= 600000 * MRP)
    general = Or(typ == 1, typ == 2)
    return se, simpl, general


def domain(typ, m, Y, e):
    return And(typ >= 0, typ <= 2, m >= 0, Y >= 0, e >= 0, Y <= 12 * m + 1000, m > 0)


def find_uncovered():
    typ, m, Y, e = vars_()
    se, simpl, general = preds(typ, m, Y, e)
    s = Solver(); s.add(domain(typ, m, Y, e), Not(Or(se, simpl, general)))
    if s.check() == sat:
        mod = s.model()
        return {str(v): mod[v].as_long() for v in (typ, m, Y, e)}
    return None


def find_uncovered_person_with_staff():
    typ, m, Y, e = vars_()
    se, simpl, general = preds(typ, m, Y, e)
    s = Solver(); s.add(domain(typ, m, Y, e), typ == 0, e > 0, Not(Or(se, simpl, general)))
    return s.check() == sat


def self_implies_simplified_possible() -> bool:
    """Если физлицо стало бы ИП, режимы самозанятого и упрощёнки пересекаются по доходу? Проверка: любой самозанятый (m <= 300 МРП, Y = 12 m) укладывается в предел упрощёнки."""
    typ, m, Y, e = vars_()
    s = Solver(); s.add(domain(typ, m, Y, e), typ == 0, e == 0, m <= 300 * MRP, Y == 12 * m, Y > 600000 * MRP)
    return s.check() == unsat
