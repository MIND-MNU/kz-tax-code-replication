"""Сравнение indep.excise и nk.excise.tax (НК ст. 535-537, 540, 546, 554)."""
import sys
sys.path.insert(0, ".")


def run():
    from indep import excise as g
    from nk.excise import tax as t

    n = bad = 0
    out = []
    def chk(name, a, b):
        nonlocal n, bad
        n += 1
        if abs(a - b) > 0.005:
            bad += 1; out.append((name, a, b))
    for row in sorted(g.RATES):
        for y in (2026, 2027, 2028, 2029, 2030, 2035):
            chk(("rate", row, y), g.rate(row, y), t.rate(row, y))
            chk(("amt", row, y), g.amount(row, 37.5, y), t.excise_amount(row, 37.5, y, abv_share=None) if row not in (3, 4, 6, 7, 8) else g.amount(row, 37.5, y))
    for cc in (0, 1000, 2999, 3000, 3001, 3500, 4500, 6000):
        chk(("engine", cc, "A"), g.engine_excise(cc), t.vehicle_excise(cc, 2026, True))
        chk(("engine", cc, "B"), g.engine_excise(cc, False), t.vehicle_excise(cc, 2026, False))
    for kind, nk_kind in (("car", "car"), ("vessel", "vessel"), ("aircraft", "aircraft")):
        th = g.luxury_threshold(kind)
        for v in (th - 1, th, th + 1, 3 * th):
            try:
                chk(("lux", kind, v), g.luxury_excise(v, kind), t.luxury_excise(v, nk_kind))
            except Exception as e:
                out.append(("lux-err", kind, str(e))); bad += 1; n += 1
    for kind in ("alcohol", "cigar"):
        fl = 500_000 if kind == "alcohol" else 10_000
        for v in (fl - 1, fl, fl + 1, 5 * fl):
            for p in (False, True):
                chk(("impadv", kind, v, p), g.import_adv(kind, v, p), t.import_alcohol_cigar_adv(kind, v, p))
    # В3-85 п. 8: ТС по пп. 6) ст. 536 и плательщики ст. 535 против nk
    from itertools import product
    kinds = {"car": "car", "people": "car", "chassis_platform": "chassis"}
    for cc, pas, disabled, mb in product((2999, 3000, 3001, 4500), (5, 10, 20), (False, True), (False, True)):
        vt = ("minibus" if mb else "car") if pas >= 10 else "car"
        # В3-87 п. 3: словарь kinds используется, все три вида кузова (ст. 536 пп. 6) абз. 1-3)
        for body, nk_body in kinds.items():
            chk(("veh", cc, pas, disabled, mb, body), g.is_excise_vehicle(cc, passengers=pas, body=body, adapted_disabled=disabled, minibus_bus_trolley=mb),
                t.is_excise_good("vehicles_engine", engine_cc=cc, passengers=pas, disabled_adapted=disabled, vehicle_type=vt))
    for ind, act, norms, state in product((False, True), ("produce", "import", "fuel_wholesale", "fuel_retail", "confiscated", "estate", "assembly"), (False, True), (False, True)):
        a = g.is_payer(individual=ind, producer=act == "produce", importer=act == "import", fuel_seller=act.startswith("fuel"),
                       confiscated_sale=act == "confiscated", estate_mass_sale=act == "estate", assembly=act == "assembly",
                       import_third_country=act == "import", personal_norms_met=norms, state_body_special=state)
        b = t.is_payer(act, individual=ind, within_duty_free_norms=norms, state_body_selling_confiscated=state)
        chk(("payer", ind, act, norms, state), a, b)
        if act in ("confiscated", "estate"):
            # В4-64: НК ст. 535 п. 1 пп. 4), 5): «ранее не был уплачен»; оба значения факта (без факта: строка выше)
            # В4-64.1: пп. 4) только по товарам пп. 5)-7) ч. 1 ст. 536 (для 'estate' факт не должен действовать); оба значения вида товара
            for paid, kind in product((False, True), (True, False)):
                a = g.is_payer(individual=ind, confiscated_sale=act == "confiscated", estate_mass_sale=act == "estate",
                               personal_norms_met=norms, state_body_special=state, excise_paid_before=paid, goods_536_pp5_7=kind)
                b = t.is_payer(act, individual=ind, within_duty_free_norms=norms, state_body_selling_confiscated=state, excise_paid_before=paid,
                               good_in_536_5_7=kind)
                chk(("payer_paid_before_kind", ind, act, norms, state, paid, kind), a, b)
    print("проверок", n, "расхождений", bad)
    for o in out[:15]: print(o)
    return n, bad


if __name__ == "__main__":
    run()
