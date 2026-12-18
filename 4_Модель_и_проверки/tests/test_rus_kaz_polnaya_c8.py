"""С-8: прогресс полной пересверки рус/каз и согласованность файлов."""
import csv
from pathlib import Path

R = Path(__file__).resolve().parents[1]


def _rows(name):
    with open(R / "docs/v4" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_progress_unique_and_sources_exist():
    rows = _rows("rus_kaz_polnaya_progress.csv")
    arts = [int(r["статья"]) for r in rows]
    assert len(arts) == len(set(arts))
    for a in arts:
        assert (R / "sources/nk" / f"st_{a:04d}.txt").exists()


def test_findings_only_for_checked_articles():
    done = {int(r["статья"]) for r in _rows("rus_kaz_polnaya_progress.csv")}
    for r in _rows("rus_kaz_polnaya.csv"):
        assert int(r["статья"]) in done
        assert r["класс"].split(" (")[0] in ("дефект", "неоднозначность", "стиль")
        assert r["рус дословно"] and r["каз дословно"]


def test_quotes_verbatim():
    kaz = " ".join((R / "sources/nk2025_kaz.txt").read_text(encoding="utf-8").split())
    for r in _rows("rus_kaz_polnaya.csv"):
        if r.get("исполнитель") != "6":
            continue
        ru = " ".join((R / "sources/nk" / f"st_{int(r['статья']):04d}.txt").read_text(encoding="utf-8").split())
        assert " ".join(r["рус дословно"].split()) in ru
        assert " ".join(r["каз дословно"].split()) in kaz
