"""Z3: поиск точных точек обрыва у порогов и входов, где налог убывает с ростом дохода.
Модель налога упрощёнки с вычетом зарплат (НК ст. 724 п. 1 абз. 2, ст. 726): постоянный месячный доход m, зарплаты w, 12 месяцев.
Триггер: первый месяц k, где k*m > T (T = 24 000 x 4325). Налог = 4% x (12m - w x (12 - k + 1)), если триггер наступил."""
from z3 import Int, Solver, If, Or, And, sat, Optimize


def cliff_search(w=3_000_000, T=24000 * 4325):
    m = Int('m')
    k = Int('k')                                   # номер месяца триггера 1..12, 13 = триггера нет
    s = Solver()
    s.add(m > 0, m <= 50_000_000)
    s.add(Or(*[And(k == i, i * m > T, (i - 1) * m <= T) for i in range(1, 13)], And(k == 13, 12 * m <= T)))
    tax100 = 4 * (12 * m - If(k <= 12, w * (13 - k), 0))      # налог x 100 (целые)
    m2 = Int('m2'); k2 = Int('k2')
    s.add(m2 == m + 1)
    s.add(Or(*[And(k2 == i, i * m2 > T, (i - 1) * m2 <= T) for i in range(1, 13)], And(k2 == 13, 12 * m2 <= T)))
    tax2 = 4 * (12 * m2 - If(k2 <= 12, w * (13 - k2), 0))
    s.add(tax2 < tax100)
    return s


def first_cliff(w=3_000_000):
    """Наименьший месячный доход m, при котором рост на 1 тг в месяц снижает налог (None, если таких нет)."""
    s = cliff_search(w)
    opt = Optimize()
    opt.add(s.assertions())
    opt.minimize(Int('m'))
    if opt.check() == sat:
        return opt.model()[Int('m')].as_long()
    return None


if __name__ == '__main__':
    print(first_cliff())
