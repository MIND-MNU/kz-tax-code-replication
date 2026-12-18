"""Сравнение indep.gaming и nk.gambling.tax (НК ст. 605-609): ставки, плательщик, доли месяца."""
import sys
sys.path.insert(0, ".")


def run():
    from itertools import product
    from indep import gaming as g
    from nk.gambling import tax as t

    M = {"table": "game_table", "machine": "slot_machine", "totalizator": "totalizator_desk", "e_totalizator": "totalizator_electronic_desk",
         "bookmaker": "bookmaker_desk", "e_bookmaker": "bookmaker_electronic_desk"}
    n = bad = 0
    diffs = []
    for o, mrp in product(M, (4325, 4500, 5000)):
        n += 1
        if g.monthly_rate(o, mrp) != t.monthly_tax(M[o], mrp):
            bad += 1; diffs.append(("rate", o, mrp))
    for le, a in product((True, False), ("casino", "slot_hall", "totalizator", "bookmaker", "lottery")):
        n += 1
        if g.is_payer(le, a) != t.is_payer(le, a):
            bad += 1; diffs.append(("payer", le, a))
    for d in range(1, 32):
        n += 2
        if g.month_factor(commissioned_day=d) != t.month_fraction(d, "commissioned"): bad += 1; diffs.append(("comm", d))
        if g.month_factor(retired_day=d) != t.month_fraction(d, "retired"): bad += 1; diffs.append(("ret", d))
    # ввод и выбытие в одном месяце (месяц 2)
    same = []
    for c, r in product(range(1, 32), repeat=2):
        if r < c:
            continue
        n += 1
        a = g.quarter_tax([("machine", [0, g.month_factor(c, r), 0])])
        b = t.quarter_tax("slot_machine", commission=(2, c), retirement=(2, r))
        if abs(a - b) > 0.01:
            bad += 1; same.append((c, r, a / g.monthly_rate("machine"), b / g.monthly_rate("machine")))
    print("проверок", n, "расхождений", bad, "из них в одном месяце", len(same))
    print(diffs[:5]); print(same[:5])
    return n, bad


if __name__ == "__main__":
    run()
