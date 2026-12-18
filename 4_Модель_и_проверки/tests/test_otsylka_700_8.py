"""Н2-4-Б53 (сертификат N2_4_Б53.lean): в статьях 132-135 (глава 11) нет слова «Параграф», в главе 10 есть параграфы 1-3."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def n(art):
    return (ROOT / f"sources/nk/st_{art}.txt").read_text(encoding="utf-8").count("Параграф")


def test_gl11_bez_paragrafov():
    assert [n(a) for a in ("0132", "0133", "0134", "0135")] == [0, 0, 0, 0]


def test_gl10_paragrafy():
    assert "Параграф 1. Зачет и возврат" in (ROOT / "sources/nk/st_0119.txt").read_text(encoding="utf-8")
    assert "Параграф 2." in (ROOT / "sources/nk/st_0124.txt").read_text(encoding="utf-8")
    assert "Параграф 3." in (ROOT / "sources/nk/st_0129.txt").read_text(encoding="utf-8")
