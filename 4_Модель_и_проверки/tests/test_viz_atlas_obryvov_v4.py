"""12.V6: атлас обрывов строится из переписи находок, числа равны файлу."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_viz_atlas_obryvov", ROOT / "tools" / "make_viz_atlas_obryvov.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_atlas_counts_equal_perepis(tmp_path):
    m = _load()
    m.OUT = tmp_path
    items = m.load()
    with open(ROOT / "data/results/v3_karta_obryvov_perepis.csv", encoding="utf-8", newline="") as f:
        per = list(csv.DictReader(f))
    assert len(items) == len(per) == 56
    res = m.build(items)
    assert sum(res["per_tax"].values()) == len(per)
    assert res["inpop"] == sum(1 for r in per if r["out_of_population"] == "False")
    assert "не определён" not in res["per_tax"]


def test_tax_by_article_ranges():
    m = _load()
    assert m.tax_of(99) == "Общая часть и администрирование"
    assert m.tax_of(503) == "НДС" and m.tax_of(723) == "Спецрежимы" and m.tax_of(382) == "ИПН"
    assert m.tax_of(565) == "Транспортный налог" and m.tax_of(841) == "Переходные положения"


def test_ndc_cliff_goes_to_vat_not_registration_chapter():
    m = _load()
    by = {i["id"]: i for i in m.load()}
    assert by["Н-11"]["tax"] == "НДС"  # ст. 99 п. 4 общая часть, ст. 101, ст. 503: НДС


def test_atlas_carriers_equal_csv(tmp_path):
    """Б3-105 п. 3: число носителей в svg совпадает с v3_karta_obryvov.csv."""
    import re
    m = _load()
    m.OUT = tmp_path
    items = m.load()
    m.build(items)
    svg = (ROOT / "reports/v4/viz/atlas_obryvov.svg").read_text(encoding="utf-8")
    with open(ROOT / "data/results/v3_karta_obryvov.csv", encoding="utf-8", newline="") as f:
        rows = {r["id"]: int(r["carriers_exact_hh"] or 0) + int(r["carriers_exact_subj"] or 0) for r in csv.DictReader(f)}
    for fid in ("Н2-8", "Н2.1-4", "Н3.5-53"):
        got = re.findall(re.escape(fid) + r": носителей (\d+)", svg)
        assert got and all(int(g) == rows[fid] for g in got), fid
    assert rows["Н3.5-53"] == 0


def test_tax_ranges_match_toc():
    """Г4-28: границы налогов совпадают с разделами sources/nk/_оглавление.md."""
    import re
    m = _load()
    sec, cur = {}, None
    for line in open(ROOT / "sources/nk/_оглавление.md", encoding="utf-8"):
        h = re.match(r"## РАЗДЕЛ (\d+)\.", line)
        if h:
            cur = int(h.group(1))
        a = re.match(r"- ст\. (\d+)", line)
        if a and cur:
            sec.setdefault(cur, []).append(int(a.group(1)))
    for razdel, name in ((5, "КПН"), (6, "ИПН"), (7, "НДС"), (4, "Общие положения по доходам")):
        assert m.tax_of(min(sec[razdel])) == name and m.tax_of(max(sec[razdel])) == name
    assert m.tax_of(233) == m.tax_of(357) == "КПН"
    assert m.tax_of(360) == m.tax_of(446) == "ИПН" and m.tax_of(447) == "НДС"
    assert m.tax_of(612) not in ("Налог на имущество", "Транспортный налог", "Земельный налог")
