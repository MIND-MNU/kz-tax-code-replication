"""Т-19: docs/v4/web/index.html собирается из data.json и README рисунков; страница без скриптов и внешних ресурсов."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_web_index_v4 as mwi  # noqa: E402

PAGE = ROOT / "docs" / "v4" / "web" / "index.html"
DATA = ROOT / "docs" / "v4" / "web" / "data.json"


def _data():
    return json.loads(DATA.read_text(encoding="utf-8"))


def test_index_matches_build():
    # Если data.json или рисунки поменялись: python3 tools/make_web_index_v4.py
    assert PAGE.read_text(encoding="utf-8") == mwi.build_html()


def test_no_scripts_no_external_resources():
    text = PAGE.read_text(encoding="utf-8")
    assert "<script" not in text.lower()
    assert "<link" not in text.lower()
    assert not re.search(r'(src|href)="https?://', text)


def test_all_figures_exist_and_are_linked():
    text = PAGE.read_text(encoding="utf-8")
    srcs = re.findall(r'<img src="\.\./\.\./\.\./reports/v4/fig/([^"]+)"', text)
    figs = mwi.parse_figures(mwi.FIG_README)
    assert len(srcs) == len(figs) == 15
    for name in srcs:
        assert (ROOT / "reports" / "v4" / "fig" / name).is_file(), name


def test_table_rows_are_verbatim_counts():
    text = PAGE.read_text(encoding="utf-8")
    d = _data()
    expected = sum(len(b["rows"]) for b in d["blocks"].values())
    body_rows = len(re.findall(r"<tbody>.*?</tbody>", text, flags=re.S))
    assert body_rows == len(d["blocks"])
    tr_in_tbody = sum(len(re.findall(r"<tr>", m)) for m in re.findall(r"<tbody>(.*?)</tbody>", text, flags=re.S))
    assert tr_in_tbody == expected


def test_nahodki_listed_in_full():
    text = PAGE.read_text(encoding="utf-8")
    items = _data()["nahodki"]["items"]
    # число находок из реестра docs/v4/nahodki.md (было 43; 10.12.2026 добавлены Н4.13-Н4.17)
    zagolovki = [ln for ln in (ROOT / "docs" / "v4" / "nahodki.md").read_text(encoding="utf-8").splitlines() if ln.startswith("## Н4.")]
    assert text.count('<span class="id">') == len(items) == len(zagolovki) >= 43
