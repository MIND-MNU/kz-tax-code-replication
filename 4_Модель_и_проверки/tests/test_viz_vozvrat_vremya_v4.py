"""12.V3: рисунок сроков возврата берёт сроки из vozvrat_sroki_po_godam.csv."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_law_days_by_year(tmp_path):
    spec = importlib.util.spec_from_file_location("mv", ROOT / "tools" / "make_viz_vozvrat_vremya.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.OUT = tmp_path
    res = m.build()
    assert res["law"][2019] == 122 and res["law"][2022] == 150 and res["law"][2026] == 125
    assert res["simp"][2026] == 38 and (tmp_path / "vozvrat_vremya.svg").exists()
