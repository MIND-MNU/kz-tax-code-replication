"""12.V8: карта решений маслихатов по областям строится из docs/v4/maslihaty_model.csv (строки «да»)."""
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_karta_maslihaty", ROOT / "tools" / "make_karta_maslihaty.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_karta_sums_equal_model(tmp_path, monkeypatch):
    m = _load()
    monkeypatch.setattr(m, "OUT_DIR", tmp_path)
    rows, dec = m.load()
    # решения «да» в модели: строки «НЕТ» не решения и в карту не входят
    assert len(dec) == sum(1 for r in rows if r["число_есть_в_тексте"] == "да") == 81
    res = m.build(dec)
    assert sum(c["n"] for c in res["cells"].values()) == res["total"] == 66
    assert res["regions"] == 7
    # ВКО записана в двух написаниях: 21 + 8 строк в модели, одна область на карте
    assert sum(1 for r in rows if r["область"].startswith("Восточно-Казахстанская")) == 29
    assert "Восточно-Казахстанская" in res["order"]
    # ни одной строки без области среди решений
    assert all(r["область"].strip() for r in dec)


def test_csv_and_svg_written(tmp_path, monkeypatch):
    m = _load()
    monkeypatch.setattr(m, "OUT_DIR", tmp_path)
    rows, dec = m.load()
    m.build(dec)
    with open(ROOT / "docs" / "v4" / "maslihaty_karta.csv", encoding="utf-8", newline="") as f:
        out = list(csv.DictReader(f))
    assert sum(int(r["решений"]) for r in out) == 66  # Г4-60: уникальные решения, строк модели 81
    assert (tmp_path / "maslihaty_karta.svg").read_text(encoding="utf-8").startswith("<svg")


def test_zem_sloi_tolko_nalog_st582():
    """Г4-47: в слое zem нет платы по Земельному кодексу: коэффициент вне [0,5; 1,5] и процент вне [-50, 50] не допускаются."""
    import re
    m = _load()
    rows, dec = m.load()
    assert {r["вид"] for r in rows} == {"726", "zem", "не_решение"}   # Е4-1: 12 строк не решения маслихатов
    zem = [r for r in dec if r["вид"] == "zem"]
    assert zem
    for r in zem:
        v = re.sub(r"(приложение|приложения|статьями|ст\.|районы)\s*[\d ,и-]+", "", r["значение"])
        nums = [float(x.replace(",", ".")) for x in re.findall(r"[-+]?\d+(?:[.,]\d+)?", v)]
        assert nums, r["ngr"]
        for x in nums:
            assert -50 <= x <= 50, (r["ngr"], x)
            assert not (0 < abs(x) < 5), (r["ngr"], x)  # похоже на коэффициент платы 0,5-1,5
    # плата ЗК вынесена из модели
    with open(ROOT / "docs" / "v4" / "maslihaty_vne_modeli.csv", encoding="utf-8", newline="") as f:
        vne = {r["ngr"]: r for r in csv.DictReader(f)}
    for n in ["V25I0031019", "V25TB527606", "V25D0621605", "V25N1041510", "G25V024194M", "G25U017237M", "V25PD763714", "V24CD867804"]:
        assert vne[n]["вид"] == "плата ЗК, вне модели"
        assert n not in {r["ngr"] for r in rows}
    # налоговые земельные решения остались в zem
    assert {"G25UP32198M", "G25FE30523M", "G25VL00344M", "G25SA00629M", "G25SE00331M", "G25SN00353M"} <= {r["ngr"] for r in zem}
