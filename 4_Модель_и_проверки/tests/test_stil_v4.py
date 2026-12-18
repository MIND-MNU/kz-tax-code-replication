"""Т-15: проверка стиля отчётов этапа 12 (tools/check_stil.py). Текст отчётов скрипт не меняет."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("check_stil", ROOT / "tools" / "check_stil.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_dash_found():
    m = _load()
    found = m.scan_text("Норма — важна.\n")
    assert [(n, c) for n, c, _ in found] == [(1, "длинное тире")]


def test_semicolon_and_quotes_found():
    m = _load()
    found = m.scan_text('Первое; второе и "цитата".\n')
    cats = sorted(c for _, c, _ in found)
    assert cats == ["английские кавычки", "точка с запятой"]


def test_code_span_and_fence_ignored():
    m = _load()
    text = "Имя `a;b\"c` здесь.\n```\nx; \"y\" —\n```\nДальше «ёлочки».\n"
    assert m.scan_text(text) == []


def test_bureau_phrase_with_yo_normalized():
    m = _load()
    found = m.scan_text("Следует отметить, что ВЫШЕИЗЛОЖЕННОЕ важно.\n")
    cats = [c for _, c, _ in found]
    assert cats == ["канцелярский оборот", "канцелярский оборот"]
    found2 = m.scan_text("Таким образом, итог.\n")
    assert found2 and found2[0][1] == "канцелярский оборот"


def test_line_numbers_are_real():
    m = _load()
    found = m.scan_text("ок\nок\nнорма; ок\n")
    assert found == [(3, "точка с запятой", "норма; ок")]


def test_report_written_and_covers_reports_v4():
    m = _load()
    results = m.scan_reports()
    assert results, "в reports/v4 нет отчётов"
    text = m.build_report(results)
    assert "Текст отчётов не правился" in text
    for name in results:
        assert name in text or not results[name]
    report = ROOT / "docs" / "v4" / "stil_proverka.md"
    assert report.exists()


def test_v3_build_report_title_and_tmp_scan(tmp_path):
    m = _load()
    (tmp_path / "r.md").write_text("Норма — важна; \"x\".\n", encoding="utf8")
    results = m.scan_reports(str(tmp_path))
    assert list(results) == ["r.md"]
    text = m.build_report(results, title="# Проверка стиля отчётов публикации 1 (Т-30)")
    assert text.startswith("# Проверка стиля отчётов публикации 1 (Т-30)")
    assert "Текст отчётов не правился" in text


def test_v3_report_written_for_reports_v3():
    m = _load()
    results, path = m.run_v3()
    assert results, "в reports/v3 нет отчётов"
    text = Path(path).read_text(encoding="utf8")
    assert text.startswith("# Проверка стиля отчётов публикации 1 (Т-30)")
    assert Path(path) == ROOT / "docs" / "v3" / "stil_proverka.md"
