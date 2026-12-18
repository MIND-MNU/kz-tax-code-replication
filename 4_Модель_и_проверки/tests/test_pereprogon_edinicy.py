"""Список единиц перепрогона (tools/pereprogon_edinicy.py): делёжка детерминирована и не зависит от PYTHONHASHSEED."""
import csv
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import pereprogon_lib as L  # noqa: E402

KOD = ("import sys; sys.path.insert(0, 'tools'); import pereprogon_edinicy as E; "
       "rows, _ = E.build(8, 4); sys.stdout.write(E.to_csv(rows))")


def _run(seed):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    r = subprocess.run([sys.executable, "-c", KOD], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout


def test_ne_zavisit_ot_hashseed():
    a, b = _run(1), _run(12345)
    assert a == b
    rows = list(csv.DictReader(a.splitlines()))
    sloi = {r["слой"] for r in rows}
    assert sloi == {"А0", "А1", "А2", "Б"}
    assert sum(r["слой"] == "А0" for r in rows) > 400
    assert len({r["единица"] for r in rows}) == len(rows), "единица встречается дважды"
    assert len({r["файл"] for r in rows}) == len(rows), "две единицы с одним файлом"


def test_hash_ustoichiv():
    # закреплённые значения: смена формулы делёжки перекинет все единицы между исполнителями
    assert [L.ispolnitel(u, 8) for u in ("Н2.3-26", "Н3.8-8", "nk/kpn/deduct_general.py::general_deduction")] == [8, 3, 8]
    assert all(1 <= L.ispolnitel(u, 10) <= 10 and 1 <= L.auditor(u, 4) <= 4 for u in ("a", "b", "Н-1"))


def test_fail_edinicy_sovpadaet_s_formuloi():
    """Записанный docs/v5/pereprogon/edinicy.csv: исполнитель и аудитор каждой строки равны формуле при N=8, M=4
    (число единиц может отставать от ядра: это снимок, формула от снимка не зависит)."""
    p = L.PP / "edinicy.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    for r in rows:
        assert int(r["исполнитель"]) == L.ispolnitel(r["единица"], 8), r["единица"]
        assert int(r["аудитор"]) == L.auditor(r["единица"], 4), r["единица"]
        assert r["файл"] == f"docs/v5/pereprogon/{r['исполнитель']}/{L.unit_filename(r['единица'])}"
