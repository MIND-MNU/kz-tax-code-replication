"""Г4-44: в docs/v4/istochniki.csv нет дословно повторенных строк."""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_net_povtorov_strok():
    rows = list(csv.reader((ROOT / "docs/v4/istochniki.csv").open(encoding="utf-8")))[1:]
    c = Counter(tuple(r) for r in rows)
    dup = [k[0] for k, v in c.items() if v > 1]
    assert not dup, f"повторены строки: {dup[:5]}"


def test_primechaniya_vap_ne_ustareli():
    t = (ROOT / "docs/v4/istochniki.csv").read_text(encoding="utf-8")
    assert "WebFetch 403" not in t and "не сверено (403)" not in t
