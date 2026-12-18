"""11.40м-хвост, запуск 8: пометки «пробел» ст. 383-566, Н3.5-50 по тексту sources/."""
import csv

R = "docs/v3/opredelennost_model_razbor.csv"
COL = "итог (источник: модель, проверено по sources/nk)"


def test_st383_p9_pp3_text():
    t = open("sources/nk/st_0383.txt", encoding="utf8").read()
    assert "на одну из наиболее поздних дат" in t
    assert "последнюю дату, предшествующую дате возникновения права собственности" in t
    k = open("sources/nk2025_kaz.txt", encoding="utf8").read()
    assert "ең соңғы күндердің біріне" in k


def test_rows_present():
    rows = [r for r in csv.DictReader(open(R, encoding="utf8"))
            if "11.40м-хвост, пробел, запуск 8" in r["сверка с реестрами"]]
    assert len(rows) == 23
    assert sum(r[COL].startswith("принято") for r in rows) == 1
    assert all(len(r[COL]) > 60 for r in rows)


def test_n3550_example_arithmetic():
    assert 8500 * 4325 == 36762500
    assert (12_000_000 - 8_000_000) * 10 // 100 == 400_000
    assert (12_000_000 - 6_000_000) * 10 // 100 == 600_000
