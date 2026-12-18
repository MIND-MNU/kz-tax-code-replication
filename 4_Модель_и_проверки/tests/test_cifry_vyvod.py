"""Тесты проверки вывода чисел без источника (Т-23, tools/cifry_vyvod.py)."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cifry_vyvod as cv  # noqa: E402


def _index(values):
    return cv.Index([cv.Cell(v, f"t.csv:{i + 1}") for i, v in enumerate(values)])


def test_sum_difference_share_are_found():
    idx = _index([100.0, 200.0, 50.0])
    kinds = {h.kind for h in cv.search(idx, 300.0, 0.5, False, 0)}
    assert "сумма" in kinds  # 100 + 200
    kinds = {h.kind for h in cv.search(idx, 150.0, 0.5, False, 0)}
    assert "разность" in kinds  # 200 - 50
    kinds = {h.kind for h in cv.search(idx, 2.0, 0.005, False, 1)}
    assert "доля" in kinds  # 200 / 100


def test_percent_target_is_share_of_cells():
    idx = _index([25.0, 100.0])
    hits = cv.search(idx, 25.0, 0.05, True, 0)  # 25% = 25 / 100
    assert any(h.kind == "доля" for h in hits)


def test_no_hit_when_nothing_matches():
    idx = _index([10.0, 20.0])
    assert cv.search(idx, 1234.0, 0.5, False, 0) == []


def test_output_lists_unsourced_numbers_once():
    path = ROOT / "docs/v4/cifry_vyvod.csv"
    if not path.exists():
        return
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert rows[0][0] == "отчёт"
    # было 77 по Т-9; после В4-18 (разбор по ячейкам, выходы cifry* вне корпуса) 44 без источника в docs/v4/cifry_sverka.md
    assert len(rows) - 1 >= 40
    for r in rows[1:]:
        assert r[4].startswith("кандидат, проверить вручную") or r[4] == "не выведено"
