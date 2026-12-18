"""Т-18: перекрёстный указатель этапа 12 (docs/v4/ukazatel.csv): целостность ссылок.

Проверяет: по одной строке на каждую находку Н4 из docs/v4/nahodki.md; файл сертификата есть на диске, если
сертификат написан; статьи НК есть в sources/nk; тесты и разделы отчётов существуют; файл совпадает с пересборкой.
"""
import csv
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "docs/v4/ukazatel.csv"
NAHODKI = ROOT / "docs/v4/nahodki.md"


def _load():
    spec = importlib.util.spec_from_file_location("make_ukazatel_v4", ROOT / "tools" / "make_ukazatel_v4.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _rows():
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _nahodki_ids():
    return re.findall(r"^## (Н4\S+?)\. ", NAHODKI.read_text(encoding="utf-8"), flags=re.M)


def test_one_row_per_finding():
    ids = _nahodki_ids()
    rows = _rows()
    assert len(ids) == len(set(ids)) == len(rows)
    assert [r["находка"] for r in rows] == ids


def test_certificate_files_exist_when_written():
    for r in _rows():
        if r["сертификат"] and not r["статус_сертификата"].startswith("не написан"):
            assert (ROOT / r["сертификат"]).exists(), r["находка"]


def test_nk_articles_exist_in_sources():
    for r in _rows():
        for a in filter(None, r["статья_НК"].split("; ")):
            if a.startswith("нет"):
                continue
            assert (ROOT / f"sources/nk/st_{int(a):04d}.txt").exists(), (r["находка"], a)


def test_tests_and_reports_exist():
    for r in _rows():
        for t in r["тест"].split("; "):
            if t == "нет":
                continue
            path = t.split(" (")[0]
            assert (ROOT / path).exists(), (r["находка"], path)
        if r["раздел_отчёта"] != "нет":
            for part in r["раздел_отчёта"].split(" | "):
                path = part.split(": ")[0]
                assert (ROOT / path).exists(), (r["находка"], path)


def test_index_matches_rebuild():
    m = _load()
    rebuilt = m.build()
    on_disk = _rows()
    assert [{k: str(v) for k, v in row.items()} for row in rebuilt] == on_disk
