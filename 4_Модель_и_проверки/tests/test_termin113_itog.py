import csv, pathlib
from nk.analysis import termin113_itog as T

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_itog_polnyj_i_shkala():
    rows = T.build()
    assert len(rows) == 115 and len({r[0] for r in rows}) == 115 and len({r[0].split(" (")[0] for r in rows}) == 113
    assert {r[1] for r in rows} <= {"Л", "В", "О1", "О2", "Н"}
    c = T.summary(rows)[0]
    assert (c["Л"], c["В"], c["О1"], c["О2"], c["Н"]) == (45, 17, 39, 12, 2)
    # Л и В на сумму не влияют, кроме двух оговорённых (причастный оборот, налог на транспорт вне волны)
    assert {r[0] for r in rows if r[1] in ("Л", "В") and r[2] == "да"} == {"признаваемых доходами", "транспортные средства"}


def test_itog_csv_sovpadaet():
    f = list(csv.DictReader((ROOT / "docs/v3/opredelennost_terminy113_itog.csv").open(encoding="utf-8")))
    assert [r["оборот"] for r in f] == [r[0] for r in T.build()]


def test_itog_a3_44_pravki():
    d = {r[0]: r for r in T.build()}
    assert d["среднемесячного дохода"][1] == "О2" and "СК ст. 211 п. 1" in d["среднемесячного дохода"][4] and "ст. 11 п. 10" not in d["среднемесячного дохода"][4].replace("ссылка на СК ст. 11 п. 10 снята", "")
    assert d["рыночной стоимости"][1] == "О1"
    assert {r[0] for r in d.values() if r[1] == "Н"} == {"рыночной стоимости (НК ст. 133 п. 6 пп. 2), ст. 370 пп. 8))", "среднемесячного дохода (СК ст. 87 п. 3)"}
    assert "ст. 320" in d["рыночной стоимости"][4] and "(12 статей)" in d["рыночной стоимости"][4] and "ст. 278 п. 1 ч. 4" in d["рыночной стоимости"][4]
    assert "ст. 294" in d["долгосрочному контракту"][4] and "ст. 699" in d["долгосрочному контракту"][4]
    assert "потери работы" in d["социальных выплат"][4] and "подпунктов в пункте нет" in d["уплаченной суммы"][4]
