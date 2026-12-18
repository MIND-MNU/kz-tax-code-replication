"""Е4-21: Н2-4-32 (НК ст. 818 п. 7, 8) и Н3.9-93 (НК ст. 421 п. 1): срок с переносом по НК ст. 64 п. 2."""
from datetime import date
from pathlib import Path

from nk.core.calendar import next_workday
from nk.subsoil.in_kind import year_settlement_due

R = Path(__file__).resolve().parents[1]
Q64 = ("если последний день срока приходится на нерабочий день, то днем окончания установленного срока исполнения налогового обязательства "
       "считается ближайший следующий за таким днем рабочий день")


def _zapis(path, nomer):
    t = (R / path).read_text(encoding="utf-8")
    a = t.index(f"## {nomer}.")
    return t[a:t.index("\n## ", a + 5)]


def test_norma_i_daty():
    assert (R / "sources/nk/st_0064.txt").read_text(encoding="utf-8").split("\n")[6].startswith("При этом " + Q64)
    assert date(2027, 4, 10).weekday() == 5 and date(2027, 2, 25).weekday() == 3 and date(2027, 1, 1).weekday() == 4
    assert next_workday(date(2027, 4, 10)) == date(2027, 4, 12) and next_workday(date(2027, 2, 25)) == date(2027, 2, 25)


def test_n2_4_32():
    due = year_settlement_due(2026)
    assert due == date(2027, 4, 12) and (due - date(2027, 2, 25)).days == 46
    assert (date(2027, 4, 10) - date(2027, 2, 25)).days == 44   # между номинальными датами
    z = _zapis("docs/v2/nahodki.md", "Н2-4-32")
    assert Q64 in z and "10.04.2027 приходится на субботу" in z and "12 апреля 2027 года 46 дней" in z and "44 дня" in z
    # вывод находки не меняется: сроки п. 7 и п. 8 расходятся и с переносом, и без него
    assert due > date(2027, 2, 25) and "расходятся" in z.split("\n")[0]
    c = (R / "lean/Certificates/nahodki/N2_4_32.lean").read_text(encoding="utf-8")
    assert "theorem raznitsa_46" in c and "= 46 := by decide" in c and "различается на 46 дней" in c and Q64 in c
    assert "sorry" not in c and "native_decide" not in c and "axiom" not in c


def test_n3_9_93():
    z = _zapis("docs/v3/nahodki.md", "Н3.9-93")
    assert Q64 in z and "10.04.2027 приходится на субботу" in z and "срок уплаты 12 апреля 2027 года" in z
    assert date(2027, 3, 31).timetuple().tm_yday == 90 and date(2027, 4, 12).timetuple().tm_yday == 102
    c = (R / "lean/Certificates/nahodki/N3_9_93.lean").read_text(encoding="utf-8")
    assert "theorem srok_ru_perenos" in c and Q64 in c and "12 апреля 2027 года" in c
    assert "sorry" not in c and "native_decide" not in c and "axiom" not in c
