"""Карты отсылок по налогам (12.V1): числа берутся из реестров, диапазоны тем не пересекаются."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_viz_otsylki", ROOT / "tools" / "make_viz_otsylki.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_theme_ranges_do_not_overlap():
    m = _load()
    rng = sorted(r for _, rs, _ in m.THEMES.values() for r in rs)
    for (a0, a1), (b0, b1) in zip(rng, rng[1:]):
        assert a1 < b0


def test_norm_counts_equal_registries():
    m = _load()
    norms, edges = m.load_nk_graph()
    for key, (title, ranges, color) in m.THEMES.items():
        want = 0
        for p in ("docs/pokrytie.csv", "docs/v2/pokrytie.csv"):
            with open(ROOT / p, encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    if r["глава"].startswith(m.NOT_NK_CHAPTERS):
                        continue
                    a = (r["статья"] or "").strip()
                    if a.isdigit() and m.in_ranges(int(a), ranges):
                        want += 1
        t = m.theme_data(key, norms, edges, [])
        assert t["nnorms"] == want and want > 0


def test_inner_plus_external_edges_cover_theme_edges():
    m = _load()
    norms, edges = m.load_nk_graph()
    t = m.theme_data("nds", norms, edges, [])
    rng = m.THEMES["nds"][1]
    inside = sum(1 for s, d in edges if m.in_ranges(norms[s][2], rng) and m.in_ranges(norms[d][2], rng)
                 and norms[s][2] != norms[d][2])
    assert sum(t["inner"].values()) == inside
    out = sum(1 for s, d in edges if m.in_ranges(norms[s][2], rng) and not m.in_ranges(norms[d][2], rng))
    assert sum(t["ext_out"].values()) == out


def test_svg_written_for_each_theme(tmp_path):
    m = _load()
    m.OUT = tmp_path
    res = m.build_all()
    assert len(res) == len(m.THEMES)
    for key in m.THEMES:
        assert (tmp_path / ("otsylki_%s.svg" % key)).read_text(encoding="utf-8").startswith("<svg")
