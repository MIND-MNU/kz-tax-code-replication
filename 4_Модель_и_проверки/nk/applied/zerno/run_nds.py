import csv, os
from nk.applied.zerno.vat_chain import all_rows, deal2_transfers, Chain, refund_by_participant

OUT = "docs/v4/zerno"


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = all_rows()
    keys = list(rows[0].keys())
    with open(f"{OUT}/nds_cepochki.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    rp = refund_by_participant()
    with open(f"{OUT}/nds_vozvrat_po_rezhimam.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rp[0].keys())); w.writeheader()
        for r in rp:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    t = deal2_transfers()
    with open(f"{OUT}/nds_sdelka2_potoki.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["участник", "тг на тонну зерна"])
        for k, v in t.items():
            w.writerow([k, round(v, 2)])


if __name__ == "__main__":
    main()
