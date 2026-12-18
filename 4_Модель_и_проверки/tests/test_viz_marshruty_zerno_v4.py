"""12.V4: рисунок маршрутов сверяется с marshruty_vhod.csv."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_viz_marshruty_zerno", ROOT / "tools" / "make_viz_marshruty_zerno.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_matches_route_table(tmp_path):
    m = _load()
    m.OUT = tmp_path
    res = m.build()
    rows = list(csv.DictReader(open(ROOT / "docs/v4/zerno/marshruty_vhod.csv", encoding="utf-8")))
    s = m.stats()
    assert res["routes"] == len(rows) == 6
    for r, x in zip(rows, s):
        assert abs(float(r["мин ставка тг/т"]) - x["sub"]) < 1e-6 and abs(float(r["разрыв USD/т"]) - x["gap"]) < 1e-6
    assert res["hot"] == sum(1 for x in s if x["util"] >= 0.9) and (tmp_path / "marshruty_zerno.svg").exists()
