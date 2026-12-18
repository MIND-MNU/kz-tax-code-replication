"""П-3: пунктуация reports/v3/*.md. Нет «;» и «—» вне защищённых участков, список правок на месте."""
import csv
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import punktuatsiya_t26 as p  # noqa: E402


def test_v3_net_tochek_s_zapyatoy_vne_zashchishchennykh_uchastkov():
    paths = glob.glob(os.path.join(ROOT, "reports", "v3", "*.md"))
    assert paths
    for path in paths:
        with open(path, encoding="utf-8") as f:
            assert p.leftover(f.read()) == 0, os.path.basename(path)


def test_v3_net_dlinnogo_tire():
    for path in glob.glob(os.path.join(ROOT, "reports", "v3", "*.md")):
        with open(path, encoding="utf-8") as f:
            assert "—" not in f.read(), os.path.basename(path)


def test_spisok_pravok_est_i_stroki_slovo_v_slovo_sovpadayut():
    with open(os.path.join(ROOT, "docs", "v3", "punktuaciya_pravki.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) > 500
    for r in rows:
        ok, why = p.check_pair(r["было"], r["стало"])
        assert ok, (r["отчёт"], r["строка"], why)
