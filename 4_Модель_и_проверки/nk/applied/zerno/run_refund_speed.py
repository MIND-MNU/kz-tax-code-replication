import csv, os
from nk.applied.zerno.refund_speed import scenario, BASE_DAYS, SCEN_DAYS, RATES

OUT = "docs/v4/zerno"


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for rd in ('A', 'B'):
        for bn, b in BASE_DAYS.items():
            for rn, rate in RATES.items():
                for d in SCEN_DAYS:
                    s = scenario(b, d, rate, rd)
                    rows.append({"чтение_484_для_муки": rd, "база срока": bn, "ставка": rn, "срок после, дн": d,
                                 "экономия на финансировании, тг/т": round(s['экономия_тг_т_среднее'], 1),
                                 "на тонну сделки 2 (трейдер), тг/т": round(s['экономия_тг_т_по_сделкам']['2'], 1),
                                 "прирост цены хозяйству (40% выигрыша), тг/т": round(s['прирост_цены_хозяйству_тг_т'], 1),
                                 "высвобождено капитала = разовая потребность бюджета, млрд тг": round(s['высвобождено_капитала_тг'] / 1e9, 2),
                                 "возвраты по цепочкам зерна в год, млрд тг": round(s['возвраты_в_год_тг'] / 1e9, 1)})
    with open(f"{OUT}/vozvrat_scenarii.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
