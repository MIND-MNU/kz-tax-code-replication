"""Г4-65: числа строки Н3.4-14 в docs/v3/nahodki.md совпадают с выводом scripts/lgoty_fiz_h3414.py."""
import re, subprocess, sys, pathlib
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent

@pytest.mark.slow
def test_h3414_chisla():
    out = subprocess.run([sys.executable, "scripts/lgoty_fiz_h3414.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    line = next(l for l in (ROOT / "docs/v3/nahodki.md").read_text(encoding="utf-8").splitlines() if "Пересчёт после Е3-12" in l)
    def ru(x): return x.replace(".", ",")
    m = re.search(r"с льготами суитс прямые ([\d.]+) с НДС ([\d.]+)", out)
    n = re.search(r"\nбез суитс прямые ([\d.]+) с НДС ([\d.]+)", out)
    for v in (*m.groups(), *n.groups()):
        assert ru(v) in line
    t1 = re.search(r"с льготами прямые налоги всего (\d+)", out).group(1)
    t0 = re.search(r"без прямые налоги всего (\d+)", out).group(1)
    f = lambda t: f"{int(t):,}".replace(",", " ")
    assert f(t1) in line and f(t0) in line
