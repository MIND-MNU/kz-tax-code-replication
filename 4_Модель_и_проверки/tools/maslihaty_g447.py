"""Г4-47: чистка docs/v4/maslihaty_model.csv по замечанию аудитора 4.

1) Решения об оценочных зонах и поправочных коэффициентах к базовым ставкам ПЛАТЫ за земельные участки (Земельный
   кодекс) выводятся из слоя «земельный налог» в docs/v4/maslihaty_vne_modeli.csv («плата ЗК, вне модели»).
2) Четыре решения о ставках земельного налога (НК ст. 582), размеченные imush, переводятся в zem.
3) Строки imush без числа (бюджеты, признание утратившими силу, ГЧП, профстандарт и др.) выводятся из модели ставок.
Скрипт повторяемый: второй запуск ничего не меняет.
Запуск: python3 tools/maslihaty_g447.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "docs" / "v4" / "maslihaty_model.csv"
VNE = ROOT / "docs" / "v4" / "maslihaty_vne_modeli.csv"

PLATA_ZK = {"V25I0031019", "V25TB527606", "V25D0621605", "V25N1041510", "G25V024194M", "G25U017237M"}
ZEM_NALOG = {"G25SA00629M", "G25SE00331M", "G25SN00353M", "G25VL00344M"}
# решения, которых в модели нет с самого начала (reports/v4/maslihaty_net_sverka.md)
UZHE_VNE = [
    ("V25PD763714", "Актогай", "плата ЗК, вне модели", "плата за земельные участки по ст. 11 Земельного кодекса, не НК ст. 582", 0),
    ("V24CD867804", "Байганин", "плата ЗК, вне модели", "плата за земельные участки по ст. 11 Земельного кодекса, не НК ст. 582", 0),
]


def main():
    with open(MODEL, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        rows = list(rd)
    keep, out = [], {}
    for r in rows:
        n = r["ngr"]
        if n in PLATA_ZK:
            o = out.setdefault(n, [n, r["название"], "плата ЗК, вне модели",
                                   "оценочные зоны и поправочные коэффициенты к базовым ставкам платы по Земельному кодексу, "
                                   "не налог по НК ст. 582 (коэффициенты 2,0 и 1,8 выходят за предел 50% ст. 582 п. 1)", 0])
            o[4] += 1
            continue
        if r["вид"] == "imush" and r["число_есть_в_тексте"].strip() == "НЕТ":
            o = out.setdefault(n, [n, r["название"], "не ставка, вне модели",
                                   "акт без числа ставки (бюджет, признание утратившим силу, ГЧП, стандарт и др.)", 0])
            o[4] += 1
            continue
        if n in ZEM_NALOG and r["вид"] == "imush":
            r["вид"] = "zem"
        keep.append(r)
    old = {}
    if VNE.exists():
        with open(VNE, encoding="utf-8", newline="") as f:
            for r in csv.reader(f):
                if r and r[0] != "ngr":
                    old[r[0]] = r
    with open(MODEL, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(keep)
    allv = dict(old)
    for k, v in out.items():
        allv[k] = [str(x) for x in v]
    for v in UZHE_VNE:
        allv.setdefault(v[0], [str(x) for x in v])
    with open(VNE, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["ngr", "название", "вид", "причина", "строк в бывшей модели"])
        for k in sorted(allv):
            w.writerow(allv[k])
    print("строк модели:", len(keep), "вне модели решений:", len(allv))


if __name__ == "__main__":
    main()
