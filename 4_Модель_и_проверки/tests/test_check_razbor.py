"""Т-4 (PLAN4.md): механическая проверка разбора 11.40м-хвост, tools/check_razbor.py."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check_razbor as cr  # noqa: E402


def test_index_has_nk_118_social_and_osms():
    idx = cr.build_index()
    assert "267" in idx["nk"]
    assert "118" in idx["sk"]
    assert "29" in idx["osms"]


def test_parse_point_and_subpoints():
    assert cr.parse_point("п. 2 пп. 1), 3)") == ("2", ["1", "3"])
    assert cr.parse_point("пп. 6)") == (None, ["6"])
    assert cr.parse_point("п. 4 пп. 4.1), 4.5)")[0] == "4"


def test_format_labels_not_checked_as_points():
    assert cr.is_format_label("абз. 3")
    assert cr.is_format_label("часть вторая статьи 536")
    assert not cr.is_format_label("п. 4 пп. 2) ч. 3-5")


def test_quote_must_be_verbatim():
    text = "а б в. Наиболее поздняя из дат применяется."
    assert cr.quote_missing("наиболее поздняя из дат", text.lower()) == []
    assert cr.quote_missing("совсем другая фраза", text.lower()) == ["совсем другая фраза"]


def test_run_flags_missing_point_and_quote():
    idx = cr.build_index()
    rows = [{"акт": "nk", "статья": "267", "пункт": "п. 99", "суть пометки": "«совсем не из текста статьи»"}]
    res = cr.run(index=idx, rows=rows)
    assert res[0][4] == ["нет пункта 99"]
    assert [q for q, _ in res[0][5]] == ["совсем не из текста статьи"]


# Т-22 (08.12.2026): ложные срабатывания разбора убраны, реальные расхождения остаются.

def test_podpunkt_is_not_point():
    # «подп. 2)» раньше читалось как «п. 2»
    assert cr.parse_point("подп. 2) п. 1") == ("1", ["2"])
    assert cr.parse_point("пп. 1), 2)") == (None, ["1", "2"])


def test_dotted_and_dashed_numbers():
    assert cr.parse_point("п. 4 пп. 4.1), 4.5)") == ("4", ["4.1", "4.5"])
    assert cr.parse_point("п. 1-1") == ("1-1", [])
    assert cr.parse_point("п. 5)") == (None, ["5"])  # подпункт, записанный как пункт


def test_parenthesized_text_is_not_parsed():
    assert cr.parse_point("п. 1 ст. 841 (новая редакция подп. 2) п. 5 ст. 382)") == ("1", [])


def test_table_and_abzac_labels():
    assert cr.is_format_label("п. 22 таблицы")
    assert cr.is_format_label("абзац первый (вводная часть)")
    assert not cr.is_format_label("п. 2 (абзац второй)")  # абзац внутри пункта 2 проверяется по пункту 2


def test_point_written_as_subpoint_in_unnumbered_article():
    text = "Статья 9.\nОбщие положения.\n1) первое\n1-1) второе\n2) третье\n"
    problems, note = cr.check_point_ex(text, "1", [])
    assert problems == [] and "записан подпунктом 1)" in note
    problems, note = cr.check_point_ex(text, "1-1", [])
    assert problems == [] and "1-1" in note
    problems, _ = cr.check_point_ex(text, "7", [])
    assert problems == ["нет пункта 7"]


def test_subpoint_with_dot_is_checked():
    text = "1. x\n4.1) первое\n4.5) второе\n"
    problems, note = cr.check_point_ex(text, "4", ["4.1", "4.5"])
    assert problems == ["нет пункта 4"]  # подпункты 4.1) и 4.5) в тексте есть, пункта 4. нет
    assert cr.check_point_ex(text, None, ["4.1"]) == ([], "")
    assert cr.check_point_ex(text, None, ["4.2"]) == (["нет подпункта 4.2)"], "")


def test_quote_compare_ignores_case_yo_and_dashes():
    text = "а б в. Наиболее поздняя из дат применяется — в срок."
    assert cr.quote_missing("НАИБОЛЕЕ ПОЗДНЯЯ из дат", cr._key(text)) == []
    assert cr.quote_missing("в срок", cr._key(text)) == []
