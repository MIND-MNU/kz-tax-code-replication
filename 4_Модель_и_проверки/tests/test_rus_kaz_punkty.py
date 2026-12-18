"""С-8б: построчная запись сверки рус/каз по пунктам (docs/v4/rus_kaz_punkty.csv)."""
import csv
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "tools"))
import rus_kaz_mech as m  # noqa: E402


def _rows():
    with open(R / "docs/v4/rus_kaz_punkty.csv", encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["исполнитель"] == "6"]


def test_rows_wellformed():
    for r in _rows():
        assert r["совпадает"] in ("да", "нет")
        assert len(r["основание"].split()) >= 5
        assert (R / "sources/nk" / f"st_{int(r['статья']):04d}.txt").exists()


def test_every_punkt_of_checked_articles_recorded():
    rows = _rows()
    for a in sorted({int(r["статья"]) for r in rows}):
        n_rec = sum(1 for r in rows if int(r["статья"]) == a)
        keys = [k for k in m.split(m.ru_article(a)) if k != "0"] + (["0"] if m.split(m.ru_article(a)).get("0") else [])
        assert n_rec >= len(keys), a


def test_mismatch_rows_are_in_polnaya():
    with open(R / "docs/v4/rus_kaz_polnaya.csv", encoding="utf-8", newline="") as f:
        pol = {(int(r["статья"]), r["пункт"]) for r in csv.DictReader(f)}
    for r in _rows():
        if r["совпадает"] == "нет":
            assert (int(r["статья"]), r["пункт"]) in pol, r
