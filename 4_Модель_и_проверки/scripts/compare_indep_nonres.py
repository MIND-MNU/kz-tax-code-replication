"""Сравнение indep.nonres и nk.nonres (НК ст. 682, 684)."""
import sys
sys.path.insert(0, ".")


def run():
    from itertools import product
    from indep import nonres as g
    from nk.nonres import rates as r, withholding as w
    M = {"other": "other", "insurance": "insurance", "reinsurance": "reinsurance", "carriage": "carriage", "gain_div_roy": "gain_dividend_interest_royalty", "royalty_interest": "royalty_interest",
         "dividend_25": "dividend_25", "debt_interest": "loan_or_debt_interest", "art693_p3": "art693_p3", "gambling": "gambling"}
    n = bad = 0; out = []
    incs = (0, 1000, 8_500 * 4325, 8_500 * 4325 + 1, 230_000 * 4325, 230_000 * 4325 + 1000, 2_000_000_000)
    for c, inc, haven, astana, pe, y, tr, whole in product(M, incs, (False, True), (False, True), (False, True), (2026, 2028, 2029), (None, 0.1), (False, True)):
        n += 1
        a = g.tax_at_source(c, inc, haven=haven, astana_art17=astana, has_pe=pe, year=y, treaty_rate=tr, pe_whole_article=whole, treaty_over_haven=True, astana_over_haven=False)
        b = r.tax_at_source(M[c], inc, haven=haven, astana_hub_art17=astana, has_pe=pe, year=y, treaty_rate=tr, pe_exclusion_whole_article=whole)
        if abs(a - b) > 0.005:
            bad += 1; out.append((c, inc, haven, astana, pe, y, tr, whole, a, b))
    import datetime
    for k in range(0, 365, 7):
        d = datetime.date(2026, 1, 1) + datetime.timedelta(days=k)
        n += 1
        if g.month_end_plus_25(d) != w.month_end_plus_25(d):
            bad += 1; out.append(("deadline", d))
    # число точек, где по тексту (п. 2 выше договора) результат иной, чем у nk
    text_diff = 0
    for c, inc, y in product(M, incs, (2026,)):
        a = g.tax_at_source(c, inc, haven=True, year=y, treaty_rate=0.05)
        b = r.tax_at_source(M[c], inc, haven=True, year=y, treaty_rate=0.05)
        if abs(a - b) > 0.005: text_diff += 1
    print("точек, где п. 2 ст. 682 выше договора по тексту, а nk берёт договор:", text_diff, "из", len(M) * len(incs))
    print("проверок", n, "расхождений", bad)
    for o in out[:10]: print(o)
    return n, bad


if __name__ == "__main__":
    run()
