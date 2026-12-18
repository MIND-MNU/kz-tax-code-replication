"""П-1 PLAN4.md, нечётные строки: разметка и правки цитат публикации 1."""
import csv
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rows(name):
    with open(os.path.join(ROOT, "docs", "v3", name), encoding="utf8") as f:
        return list(csv.reader(f))[1:]


def test_razmetka_310_strok():
    rows = _rows("citaty_razmetka.csv")
    assert len(rows) == 310
    assert {r[4] for r in rows} <= {"Ц", "Т", "С"}
    assert [int(r[0]) for r in rows] == list(range(1, 620, 2))


def test_pravki_primeneny_i_dosloven():
    pr = [r for r in _rows("citaty_pravki.csv") if "исполнитель 8" not in r[5]]  # строки исполнителя 8 проверяет его тест
    assert len(pr) >= 10
    for path, line, was, now, art, src in pr:
        with open(os.path.join(ROOT, path), encoding="utf8") as f:
            text = f.read()
        assert now in text and was not in text
        assert art and src


def test_ispravlennye_tsitaty_est_v_sources():
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import citaty_p1 as c
    corpus = [(n, re.sub(r"[–—]", "-", t)) for n, t in c.load()]
    for r in [r for r in _rows("citaty_pravki.csv") if "исполнитель 8" not in r[5] and "дословного текста в sources/ нет" not in r[5]]:
        frag = re.sub(r"^рус ", "", r[3]).strip("«»")
        parts = [re.sub(r"[–—]", "-", c.fold(p)).strip(" ,;:.«»") for p in re.split(r"…|\.\.\.", frag)]
        parts = [p for p in parts if len(p) >= 2]
        for p in parts:
            assert any(p in t for _, t in corpus), p
