"""Г4-64: числа Н3.6-25 в docs/v3/nahodki.md совпадают с nk/analysis/poisk_doli.py."""
from pathlib import Path

from nk.analysis import poisk_doli as p

ROOT = Path(__file__).resolve().parents[1]


def f(x, d=1):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def test_n36_25_chisla_iz_koda():
    line = next(l for l in (ROOT / "docs/v3/nahodki.md").read_text(encoding="utf-8").splitlines()
                if l.startswith("Субъект: учредитель ТОО (субъект 145"))
    s, o = p.summary(), p.summary_once()
    for v in (s["saving_country_bn"], s["lo_bn"], s["hi_bn"], o["once_bn"], o["lo_bn"], o["hi_bn"]):
        assert f(float(v)) in line, f(float(v))
