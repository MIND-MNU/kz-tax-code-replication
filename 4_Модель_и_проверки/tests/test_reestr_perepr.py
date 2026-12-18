"""Реестры находок приведены к итогам перепроверки 10.12.2026 (SOSTOYANIE п. 5.5): у каждой записи из docs/v5/reestr_55.csv
в реестре есть ровно один абзац «Обновление (перепроверка 10.12.2026, <файл единицы>)»."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPISOK = ROOT / "docs" / "v5" / "reestr_55.csv"
METKA = "Обновление (перепроверка 10.12.2026"


def _rows():
    with SPISOK.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _zapis(reestr: str, nid: str) -> str:
    t = (ROOT / reestr).read_text(encoding="utf-8")
    m = re.search(r"^## " + re.escape(nid) + r"(?=[.\s:]).*?(?=^## |\Z)", t, flags=re.M | re.S)
    assert m, f"нет записи {nid} в {reestr}"
    return m.group(0)


def test_spisok_polnyy():
    rows = _rows()
    assert len(rows) == 221 and len({r["id"] for r in rows}) == 221


def test_obnovlenie_v_kazhdoy_zapisi():
    bad = [r["id"] for r in _rows() if METKA not in _zapis(r["реестр"], r["id"]) or r["файл единицы"] not in _zapis(r["реестр"], r["id"])]
    assert not bad, bad[:20]


def test_bez_dubley():
    bad = [r["id"] for r in _rows() if _zapis(r["реестр"], r["id"]).count(METKA) != 1]
    assert not bad, bad[:20]


def test_etap12_vse_zapisi():
    """Все записи этапа 12 (docs/v4/nahodki.md) перепроверены на исправленном ядре: список docs/v5/reestr_v4.csv полный,
    у каждой записи ровно один абзац «Обновление (перепроверка 10.12.2026, исправленное ядро)»."""
    t = (ROOT / "docs" / "v4" / "nahodki.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"^## (Н4[^\s]*?)\.?\s", t, flags=re.M))
    with (ROOT / "docs" / "v5" / "reestr_v4.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    perepr = {r["id"] for r in rows}
    # находки исследований 9.6-9.10 (Н4.13-Н4.17) посчитаны 10.12.2026 уже на исправленном ядре, перепроверки не требуют
    novye = {i for i in ids if re.match(r"Н4\.1[3-7]-", i)}
    assert perepr == ids - novye and len(rows) == 43 and len(novye) == 15
    bad = [r["id"] for r in rows if _zapis("docs/v4/nahodki.md", r["id"]).count(METKA + ", исправленное ядро)") != 1]
    assert not bad, bad
