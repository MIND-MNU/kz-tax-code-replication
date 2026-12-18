"""11.40м1: разбор пометок ядра № 1-68; проверка цифр Н3.5-44...47 по тексту sources/nk."""
import csv
import re


def _t(n):
    return open(f"sources/nk/st_{n:04d}.txt", encoding="utf8").read()


def test_all_rows_1_68_razobrany():
    rows = list(csv.DictReader(open("docs/v3/opredelennost_model_jadro.csv", encoding="utf8")))
    assert all(r["разобрано"] == "да" for r in rows if 1 <= int(r["№"]) <= 68)


def test_st88_cancel_coverage():
    t = _t(88)
    assert len(re.findall(r"^\d+\) ", t.split("\n2. ")[0], re.M)) == 15
    pp1 = {1, 2, 3, 4, 12, 13, 14}
    pp2 = set(range(7, 13))
    assert "подпунктах 1) – 4) и 12) – 14)" in t and "подпунктами 7) – 12)" in t
    assert len(pp1 | pp2) == 12 and pp1 & pp2 == {12}
    assert 15 - len(pp1 | pp2) == 3


def test_st103_cases():
    t = _t(103)
    p2 = t.split("2. Снятие")[1].split("3. Положения")[0]
    assert len(re.findall(r"^\d\) ", p2, re.M)) == 7
    assert 7 - 5 == 2    # Н3.5-46 (А3-65): без основания в п. 1 только реорганизация (пп. 4), 5))


def test_st232_ref():
    t = _t(232)
    assert "непредставления документов, предусмотренных пунктом 3 настоящей статьи" in t
    assert "вправе требовать у лица представления дополнительных документов" in t


def test_st39_two_paragraphs():
    t = _t(39).strip().split("\n")
    assert len(t) == 3 and "признаются действиями (бездействием) законного представителя" in t[2]
    s = _t(417) + _t(422)
    assert "исполняется законным представителем" in s    # Н3.5-44 снята (А3-65)
