"""11.44г: сетка доходов, работник с инвалидностью (социальные вычеты ст. 404, освобождение от ОПВ и ОПВР ст. 248),
indep.employee против nk.total.worker. Налоги: ИПН, ОПВ, ВОСМС, ОПВР, СО, ООСМС, СН."""
import sys
sys.path.insert(0, ".")


def run():
    from itertools import product
    from indep.employee import employee_year
    from indep.constants import MZP, MRP
    from nk import total

    incomes = sorted({0, 1, 50_000, MZP, MZP + 1, 85_000 * 2, 200_000, 8_500 * MRP // 12, 300_000, 500_000, 1_000_000, 2_000_000,
                      50 * MZP, 50 * MZP + 1, 7 * MZP + 1, 40 * MZP, 40 * MZP + 1, 4_250_000, 4_250_001, 10_000_000})
    VARS = {
        None: dict(),
        # I2: закон об ОСМС ст. 28 п. 7 пп. 1) «Освобождаются от уплаты взносов в фонд: 1) лица, указанные в пункте 1 статьи 26»,
        # ст. 26 п. 1 пп. 12) «лица с инвалидностью» (любой группы); ст. 27 п. 3 пп. 1) «От уплаты отчислений освобождаются работодатели
        # за: 1) лиц, указанных в подпунктах 1), 5), 7), 11), 12) и 13) пункта 1 статьи 26». Сверка идёт в режиме нормы: ВОСМС и ООСМС 0.
        # «other» (иной статус, не инвалидность) освобождения не даёт.
        "inv12": dict(social_deduction_mrp=5000, osms_exempt=True),
        "inv3": dict(social_deduction_mrp=882, osms_exempt=True),
        "other": dict(social_deduction_mrp=882),
    }
    n = bad = 0
    out = []
    for inc, dis, indef in product(incomes, VARS, (False, True)):
        if indef and dis != "inv12":
            continue
        kw = dict(VARS[dis])
        if indef:
            kw.update(opv_exempt=True, opvr_exempt=True)
        a = employee_year([inc] * 12, **kw)
        b = total.worker(inc, disability=dis, disability12_indefinite=indef)["taxes"]   # I2: освобождение ОСМС по умолчанию (по норме)
        m = {"ИПН": a["ipn"], "ОПВ": a["opv"], "ВОСМС": a["osms_employee"], "ОПВР": a["opvr"], "СО": a["so"], "ООСМС": a["osms_employer"], "СН": a["sn"]}
        for k, v in m.items():
            if inc <= 0:
                continue
            n += 1
            if abs(v - b.get(k, 0.0)) > 0.5:
                bad += 1; out.append((inc, dis, indef, k, round(v, 2), round(b.get(k, 0.0), 2)))
    print("проверок", n, "расхождений", bad)
    for o in out[:20]: print(o)

    # ГПХ у источника (НК ст. 439 п. 2; Соцкодекс ст. 244, 245 п. 3, ст. 248, 249): ОПВ, ВОСМС, СО, облагаемая база и ИПН.
    # Сторона nk собирается только из функций nk (nk.ipn.params, nk.social.rules.so_gph, nk.ipn.agent_source, nk.ipn.worker.ipn_scale), без значений indep.
    from indep.employee import gph_payment
    from nk.ipn.params import Params
    from nk.ipn.worker import ipn_scale
    from nk.social.rules import so_gph
    from nk.ipn.agent_source import taxable_at_source
    p = Params()
    n2 = bad2 = 0
    for inc in incomes:
        if inc <= 0:
            continue
        a = gph_payment(inc)
        opv = p.opv_rate * min(inc, p.opv_cap_mzp * p.mzp)
        vosms = p.vosms_rate * min(inc, p.vosms_cap_mzp * p.mzp)
        so = so_gph(inc, opv)
        base = taxable_at_source('gph', inc, 0.0, opv + vosms + so, 0.0, p.base_deduction_month_mrp * p.mrp)
        ipn = ipn_scale(base, p)
        for k, x, y in (("ОПВ", a["opv"], opv), ("ВОСМС", a["osms"], vosms), ("СО", a["so"], so), ("база", a["base"], base), ("ИПН", a["ipn"], ipn)):
            n2 += 1
            if abs(x - y) > 0.5:
                bad2 += 1; print("ГПХ", k, inc, x, y)
    print("ГПХ ОПВ, ВОСМС, СО, база, ИПН: проверок", n2, "расхождений", bad2)
    return n + n2, bad + bad2


if __name__ == "__main__":
    run()
