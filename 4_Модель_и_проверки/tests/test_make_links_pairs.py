import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import make_links as L


def test_two_references_in_one_line_are_both_found():
    line = "расходы по статьям 286 и статье 287 настоящего Кодекса не вычитаются"
    targets = [m.group("st") for m in L.REF.finditer(line)]
    assert targets == ["286", "287"]
