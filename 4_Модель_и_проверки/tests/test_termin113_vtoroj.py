import csv, pathlib
from nk.analysis.termin113_vtoroj import M

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_vtoroj_prohod_sovpadaet_po_naboru():
    first = {r["оборот"] for r in csv.DictReader((ROOT / "docs/v3/opredelennost_terminy113.csv").open(encoding="utf-8"))}
    assert set(M) == first and len(M) == 113
    diff = list(csv.DictReader((ROOT / "docs/v3/opredelennost_terminy113_raznoglasiya.csv").open(encoding="utf-8")))
    assert len(diff) == 51
    # типы Л и В не влияют на сумму во втором проходе
    assert not [k for k, v in M.items() if v[1] in "ЛВ" and v[2] == "да"]
    # термины, у которых второй проход нашёл определение в тексте, а первый поставил Н
    by = {r["оборот"]: r for r in diff}
    for k in ("долгосрочному контракту", "раздельный налоговый", "уплаченной суммы", "годового дохода"):
        assert by[k]["тип_первый"] == "Н" and by[k]["тип_второй"] == "О"
