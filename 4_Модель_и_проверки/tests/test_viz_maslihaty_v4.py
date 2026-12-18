"""12.V8а: рисунок о решениях маслихатов строится из csv; коридоры совпадают с таблицей regiony_poln."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_viz_maslihaty", ROOT / "tools" / "make_viz_maslihaty.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_rows_and_limits_equal_csv(tmp_path):
    m = _load()
    m.OUT = tmp_path
    poln, reg = m.load()
    res = m.build(poln, reg)
    with open(ROOT / "data/results/v3_regiony_poln.csv", encoding="utf-8", newline="") as f:
        raw = list(csv.DictReader(f))
    assert res["rows"] == len(raw)
    # Г4-16: без числового предела только строки «пределов в НК нет» (ст. 628 п. 1, 630 п. 1, 633 п. 3); ст. 653 п. 2 даёт коридор ст. 655 x2
    assert res["nolim"] == sum(1 for r in raw if "пределов в НК нет" in r["пределы"]) == 3
    assert res["withlim"] == sum(1 for r in raw if r["мин"].strip()) + 1
    assert res["withlim"] + res["nolim"] == res["rows"]
    assert res["widest"] == "602"  # придомовой участок: от 1/30 до 1, разброс 30 раз
    assert 28 < res["spread_flat"] < 30  # квартира 60 кв. м: Алматы к селу, по reports/v3/regiony.md
    assert (tmp_path / "maslihaty.svg").read_text(encoding="utf-8").startswith("<svg")
