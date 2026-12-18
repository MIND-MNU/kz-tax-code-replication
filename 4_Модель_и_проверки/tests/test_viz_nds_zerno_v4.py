"""12.V2: рисунок цепочки НДС сверяется с таблицей nds_cepochki.csv и потоками сделки 2."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_viz_nds_zerno", ROOT / "tools" / "make_viz_nds_zerno.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_matches_chain_table(tmp_path):
    m = _load()
    m.OUT = tmp_path
    res = m.build()
    rows = list(csv.DictReader(open(ROOT / "docs/v4/zerno/nds_cepochki.csv", encoding="utf-8")))
    d2 = [r for r in rows if r["сделка"].startswith("2") and r["режим_хозяйства"] == "oyr_vat"][0]
    assert abs(res["rows"][1][2] - float(d2["к_возврату"])) < 0.01
    assert abs(res["transfers"]["сумма"]) < 1e-6
    assert (tmp_path / "nds_zerno.svg").exists()
