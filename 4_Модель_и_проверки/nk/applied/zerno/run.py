import csv, os
from nk.applied.zerno.transport import table, ROUTES, min_subsidy_tg, at_elevator_price, ELEVATOR_USD_RANGE, KZT_PER_USD

OUT = "docs/v4/zerno"


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = table((10000, 20000, 25000, 30000))
    rows += [dict(x, маршрут=x["маршрут"] + " (только сверх базы)") for r in ROUTES
             for x in [__import__("nk.applied.zerno.transport", fromlist=["evaluate"]).evaluate(r, 25000, incremental_only=True)]]
    keys = list(rows[0].keys())
    for r in rows:
        for k in keys:
            r.setdefault(k, "")
    with open(f"{OUT}/marshruty_subsidiya.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    with open(f"{OUT}/marshruty_vhod.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["маршрут", "у элеватора USD/т", "перевозка USD/т", "у покупателя USD/т", "конкурент USD/т", "разрыв USD/т", "мин ставка тг/т", "база т", "предел т", "в программе", "примечание"])
        for r in ROUTES:
            w.writerow([r.name, r.elevator_usd, r.freight_usd, r.kz_landed, r.competitor_cif, r.gap_usd, round(min_subsidy_tg(r)), r.base_t, r.capacity_t, r.subsidised, r.note])
    with open(f"{OUT}/marshruty_cena_elevatora.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["цена у элеватора USD/т", "курс тг/USD", "маршрут", "разрыв USD/т", "мин ставка тг/т (перенос 1,0)", "в программе"])
        for price in ELEVATOR_USD_RANGE:
            for r in at_elevator_price(price):
                w.writerow([price, KZT_PER_USD, r.name, round(r.gap_usd, 2), round(min_subsidy_tg(r)), r.subsidised])


if __name__ == "__main__":
    main()
