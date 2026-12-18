"""Т-14: механическая проверка docs/v4/nahodki.md (tools/check_nahodki_v4.py)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import check_nahodki_v4 as t  # noqa: E402
from check_razbor import build_index  # noqa: E402


def test_razbor_norma_akt_i_punkty():
    refs = t.parse_norma("НК ст. 474 пп. 28) (x), ст. 503 п. 2 пп. 2), закон об ОСМС ст. 28 п. 3 пп. 1)-2)")
    assert refs[0] == ("nk", "474", [], [28])
    assert refs[1] == ("nk", "503", [2], [2])
    assert refs[2] == ("osms", "28", [3], [1, 2])


def test_skobki_ne_menyayut_akt():
    refs = t.parse_norma("НК ст. 474 (освобождение, ОСМС), ст. 125 п. 2")
    assert [r[0] for r in refs] == ["nk", "nk"]


def test_nk_2017_ne_proveryaetsya():
    refs = t.parse_norma("НК 2017 ст. 687 п. 1-2")
    assert refs[0][0] == "nk2017"
    assert t.check_ref(build_index(), "nk2017", "687", [1], []) == [
        "редакция НК 2017 года: текста в sources нет, не проверено"]


def test_otchet_sootvetstvuet_nahodkam():
    results, dups = t.run()
    # число находок берётся из реестра (было 43; 10.12.2026 добавлены Н4.13-Н4.17, 58), а не константой
    with open(t.NAHODKI_PATH, encoding="utf-8") as f:
        zagolovki = [ln for ln in f if ln.startswith("## Н4.")]
    assert len(zagolovki) >= 43
    assert len(results) == len(zagolovki)
    with open(os.path.join(ROOT, "docs", "v4", "nahodki_mehproverka.md"), encoding="utf-8") as f:
        assert f"Находок: {len(results)}." in f.read()   # отчёт пересобран: python3 tools/check_nahodki_v4.py
    assert dups == []
    assert {r[0] for r in results if r[2]} >= {"Н4.T4-1"}  # T9-1 закрыт сертификатом 08.12.2026
