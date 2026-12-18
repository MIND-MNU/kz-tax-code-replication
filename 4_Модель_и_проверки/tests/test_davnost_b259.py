"""Б2-59: все неявные отсылки «срок исковой давности» без ст. 65 в sources/nk (кроме ст. 65, 242, 725 и первой волны) есть в docs/v2/svyazi.csv."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))


def test_davnost_places_in_svyazi():
    from davnost_b259 import find_places
    from davnost_b259_rows import SKIP_ART
    places = [p for p in find_places() if p[0] not in SKIP_ART]
    assert len(places) == 36 and len({p[0] for p in places}) == 31
    rows = list(csv.DictReader(open(ROOT / "docs" / "v2" / "svyazi.csv", encoding="utf-8")))
    got = {(r["статья"], r["пункт"], r["подпункт"]) for r in rows if r["примечание"].startswith("Б2-59") and r["цель статья"] == "65"}
    assert {(a, p, pp) for a, p, pp, _ in places} <= got
    assert all(r["статус"] in ("учтено", "не влияет") for r in rows if r["примечание"].startswith("Б2-59"))
