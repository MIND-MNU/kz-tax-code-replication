"""Тесты tools/check_citaty.py (Т-13 PLAN4.md): проверка дословности цитат."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import check_citaty as cc  # noqa: E402


def test_fragment_found_verbatim():
    texts = {"x.txt": "Статья 1. Налог уплачивается в срок."}  # load_sources нормализует пробелы
    ok, where, missing = cc.check_fragment("уплачивается в срок", texts)
    assert ok and where == "x.txt" and missing == []


def test_ellipsis_splits_parts():
    texts = {"x.txt": "начало текста и конец текста"}
    ok, _, missing = cc.check_fragment("начало текста … конец текста", texts)
    assert ok and missing == []


def test_missing_part_reported():
    texts = {"x.txt": "начало текста"}
    ok, where, missing = cc.check_fragment("начало текста … нет такого", texts)
    assert not ok and where == "x.txt" and missing == ["нет такого"]


def test_short_fragment_not_checked():
    ok, _, missing = cc.check_fragment("а", {"x.txt": "а б в"})
    assert not ok and missing == ["а"]


def test_quote_line_numbers(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("первая строка «раз»\nвторая «два\nтри» конец\n", encoding="utf8")
    found = cc.find_quotes(str(p))
    assert found == [(1, "раз"), (2, "два три")]


def test_vid_rules():
    assert cc.vid_of("уплачивается в срок налога", True) == "цитата закона"
    assert cc.vid_of("налог", True) == "термин или короткое слово"
    assert cc.vid_of("Зерновой фонд", False) == "название или термин (предположительно)"
    assert cc.vid_of("сумма к возврату за период", False) == "слова отчёта или пояснение (предположительно)"
