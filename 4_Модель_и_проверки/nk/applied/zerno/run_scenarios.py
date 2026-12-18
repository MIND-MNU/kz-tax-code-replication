import csv, os
from nk.applied.zerno.vat_chain import deal2_measure_d
from nk.applied.zerno.scenarios import d_variants_rows,  run, totals, cut_to_min_rows, COMBOS, avg_refund_per_t, elevator_price_rows
OUT = "docs/v4/zerno"


def _w(path, rows):
    keys = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})


def main():
    os.makedirs(OUT, exist_ok=True)
    _w(f"{OUT}/mery_marshruty.csv", run())
    rows = []
    cases = {"базовая": {}, "нижняя (эластичность 0,5; ставка денег 12%)": dict(elasticity=0.5, cost_of_money=0.12),
             "верхняя (эластичность 3; ставка денег 22%)": dict(elasticity=3.0, cost_of_money=0.22),
             "субсидия только сверх базы": dict(extra_only=True), "экспортёр в убытке (КПН 0)": dict(kpn_recipient="exporter_loss"),
             "чтение Б ст. 484 п. 2 пп. 7) для муки": dict(reading="B"),
             "мера D: вычет невозвращённого НДС по ст. 257, КПН с выигрыша (Р4.1.4-1, чтение А)": dict(d_deductible=True)}
    for name, kw in cases.items():
        for c, t in totals(run(**kw)).items():
            rows.append({"случай": name, "меры": c, **t})
    _w(f"{OUT}/mery_itogo.csv", rows)
    _w(f"{OUT}/mery_snizhenie_stavki.csv", cut_to_min_rows() + cut_to_min_rows(pass_through=1.0))
    _w(f"{OUT}/mery_D_varianty.csv", d_variants_rows())
    _w(f"{OUT}/mery_D_na_tonnu.csv", [{"показатель": k, "тг_на_тонну": v} for k, v in deal2_measure_d().items()])
    _w(f"{OUT}/mery_cena_elevatora.csv", elevator_price_rows())
    print(avg_refund_per_t())


if __name__ == "__main__":
    main()
