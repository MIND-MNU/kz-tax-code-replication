"""12.V5: числа на рисунке нагрузки берутся из файлов результатов."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_viz_nagruzka", ROOT / "tools" / "make_viz_nagruzka.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_counts_equal_files(tmp_path):
    m = _load()
    m.OUT = tmp_path
    rows, cliffs, thr = m.load()
    st = m.build(rows, cliffs, thr)
    with open(ROOT / "data/results/v3_nagruzka.csv", encoding="utf-8", newline="") as f:
        data = list(csv.DictReader(f))
    assert st["subj"] == sum(1 for r in data if r["kind"] == "subj") == 1800
    assert st["hh"] == sum(1 for r in data if r["kind"] == "hh") == 3200
    # кольца: ровно столько, сколько единиц с marginal > 1 на шаге 1 тг
    want = {(r["kind"], r["id"]) for r in csv.DictReader(open(ROOT / "data/results/v3_predelnye.csv", encoding="utf-8"))
            if r["step"] == "1_tg" and float(r["marginal"]) > 1}
    assert st["scliff"] + st["hcliff"] == len(want)
    # было skip_hh 161; после правок ядра (docs/v5/yadro/w_run.md: прочие доходы домохозяйств) и пересборки v3_nagruzka.csv (R1,
    # docs/v5/yadro/r1_peresborka.md) 153: число снято с данных
    assert st["neg_subj"] == 0 and st["clip_subj"] == 0 and st["skip_hh"] == 153
    svg = (tmp_path / "nagruzka_subekty.svg").read_text(encoding="utf-8")
    assert svg.count("<circle") >= 4900 and svg.startswith("<svg")


def test_g4_15_red_lines_match_rings_and_monthly_thresholds_are_annual():
    """Г4-15: красные линии берутся из колец; пороги кодекса в МРП совпадают с доходом колец; месячные пороги x 12."""
    from nk.ipn.params import Params
    m = _load()
    rows, cliffs, thr = m.load()
    cl = m.ring_clusters(cliffs)
    mrp = Params().mrp
    bases = {b: c for (b, c) in cl}
    # самозанятый: 300 МРП в месяц = 15 570 000 в год; порог НДС: 10 000 МРП; упрощёнка: 600 000 МРП
    assert (300 * mrp * 12) in bases and bases[300 * mrp * 12] == "tax:ОПВ за себя"
    assert bases[10_000 * mrp] == "tax:НДС к уплате"
    # было: у предела упрощёнки один кластер «НДС к уплате»; после правок ядра (docs/v5/yadro/w1c_total.md: упрощёнка сверх предела,
    # w1a_nds_eksport.md) и пересборки v3_predelnye.csv (R1, docs/v5/yadro/r1_peresborka.md) у двух субъектов (1016, 1081) главная составляющая
    # скачка ИПН упрощёнки: на том же доходе два кластера, НДС среди них (снято с данных)
    assert "tax:НДС к уплате" in {c for (b, c) in cl if b == 600_000 * mrp}
    assert set(bases) == {300 * mrp * 12, 10_000 * mrp, 600_000 * mrp}
    # месячные пороги пересчитаны: self_employed_month 1 297 500 -> 15 570 000, social_tax_floor 60 550 -> 726 600
    d = {name: v for v, name, note in thr}
    assert d["self_employed_month"] == 300 * mrp * 12
    assert d["social_tax_floor"] == 60_550 * 12
    # годовые пороги не тронуты
    assert d["ipn_scale_worker"] == 36_762_500
