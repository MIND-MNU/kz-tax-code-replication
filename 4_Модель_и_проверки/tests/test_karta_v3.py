"""Карта модели (11.51): счётчики берутся из файлов, SVG собирается без сети."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_karta", ROOT / "tools" / "make_karta.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_norm_count_equals_registries_with_article():
    m = _load()
    total = 0
    for p in ("docs/pokrytie.csv", "docs/v2/pokrytie.csv"):
        with open(ROOT / p, encoding="utf-8", newline="") as f:
            total += sum(1 for r in csv.DictReader(f) if (r["статья"] or "").strip().isdigit())
    assert len(m.load_norms()) == total


def test_depth_breaks_cycles_and_counts_chain():
    m = _load()
    d, cut = m.depths(4, {(0, 1), (1, 2), (2, 0), (2, 3)})
    assert max(d) == 3 and cut == 1


def test_findings_counted_by_headers():
    m = _load()
    n = 0
    for p in m.FINDING_FILES:
        n += sum(1 for line in (ROOT / p).read_text(encoding="utf-8").splitlines() if line.startswith("## Н") and not m.is_snyata(line[3:]))
    assert len(m.load_findings()) == n   # Е4-29 п. 3: снятые на карты не идут


def test_finding_ids_are_whole_numbers_k4():
    """К-4: номер находки берётся из заголовка целиком и без точки: не «Н3.9-144.» и не обрывок «Н3.9-» от Н3.9-RK460-1."""
    m = _load()
    ids = [f[0] for f in m.load_findings()]
    assert len(ids) == len(set(ids))                      # у каждой находки свой номер
    assert not [i for i in ids if i[-1] in ".-"]
    for want in ("Н-1", "Н2-4-В12", "Н2-Б2-7", "Н3.8-3", "Н3.9-A58", "Н3.9-RK460-1", "Н3.9-781-1"):
        assert want in ids, want
    for head, want in (("Н3.9-144. НК ст. 1", "Н3.9-144"), ("Н3.9-RK92-1. НК ст. 92", "Н3.9-RK92-1"), ("Н-4. СНЯТА", "Н-4"),
                       ("Н3.8-3 ... Н3.8-5. Санкции", "Н3.8-3"), ("Н2-4-Б53. Отсылка", "Н2-4-Б53"), ("Н3.9-A130. НК", "Н3.9-A130")):
        assert m.FINDING_ID.match(head).group(1) == want
