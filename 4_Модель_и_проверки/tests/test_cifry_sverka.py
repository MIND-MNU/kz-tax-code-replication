"""Тесты сверки чисел отчётов с CSV (Т-9, tools/cifry_sverka.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cifry_sverka as cs  # noqa: E402


def test_parse_num_formats():
    assert cs.parse_num("1 234,5") == 1234.5
    assert cs.parse_num("12%") == 12.0
    assert cs.parse_num("2026-01-01") is None
    assert cs.parse_num("") is None
    assert cs.parse_num("и т. д.") is None


def test_extract_skips_refs_codes_years_headings_and_small_ints():
    md = "\n".join([
        "# 12.9 Заголовок 7,5",
        "Норма ст. 361 п. 1 пп. 2) и код 12.1.4, год 2026, 3 этапа.",
        "Ставка 0,05% и объём 6,8 млн т, сумма 1 645 млн тг.",
        "1. Пункт списка 42,5 тыс",
    ])
    nums = cs.extract_numbers(md)
    texts = [(n.text, n.scale, n.percent) for n in nums]
    assert ("0,05", 1.0, True) in texts
    assert ("6,8", 1e6, False) in texts
    assert ("1 645", 1e6, False) in texts
    assert ("42,5", 1e3, False) in texts
    found = [t for t, _, _ in texts]
    for skipped in ("12.9", "7,5", "361", "12.1.4", "2026", "3", "1"):
        assert skipped not in found, skipped


def test_tolerance_follows_decimals_in_text():
    corpus = cs.Corpus([(2.6, "a.csv")])
    n_one = cs.Number(1, "2,6", 2.6, 1, 1.0, False, "")
    assert cs.check_number(n_one, corpus) == "a.csv"
    n_big = cs.Number(1, "4", 4.0, 0, 1.0, False, "")
    assert cs.check_number(n_big, corpus) is None  # 4 при допуске ±0,5 не сходится с 2,6


def test_scale_and_percent_fallback():
    corpus = cs.Corpus([(6_800_000.0, "a.csv"), (0.12, "b.csv")])
    n_mln = cs.Number(1, "6,8", 6.8, 1, 1e6, False, "")
    assert cs.check_number(n_mln, corpus) == "a.csv"
    n_pct = cs.Number(1, "12", 12.0, 0, 1.0, True, "")
    assert cs.check_number(n_pct, corpus) == "b.csv"
    n_unit_free = cs.Number(1, "6,8", 6.8, 1, 1e6, False, "")
    corpus2 = cs.Corpus([(6.8, "c.csv")])
    assert cs.check_number(n_unit_free, corpus2) == "c.csv"  # CSV уже в млн


def test_run_on_temp_tree(tmp_path):
    (tmp_path / "docs/v4").mkdir(parents=True)
    (tmp_path / "reports/v4").mkdir(parents=True)
    (tmp_path / "docs/v4/x.csv").write_text("кол;значение;доля\nа;6800000;0,12\n", encoding="utf-8")
    (tmp_path / "docs/v4/y.csv").write_text("а;42,5\n", encoding="utf-8")
    (tmp_path / "reports/v4/r.md").write_text(
        "# Отчёт\n\nИсточник docs/v4/x.csv: 6,8 млн т, доля 12%, сумма 77,7.\n"
        "Файл с числом 42,5 не назван, он только в корпусе.\n",
        encoding="utf-8",
    )
    out = tmp_path / "out.md"
    res = cs.run(root=tmp_path, out=out)
    assert res["reports"] == 1
    assert res["in_cited_csv"] == 2          # 6,8 млн и 12%
    assert res["only_in_other_csv"] == 1     # 42,5 нашлось в y.csv, который не цитирован
    assert res["no_source"] == 1             # 77,7 нигде нет
    text = out.read_text(encoding="utf-8")
    assert "77,7" in text and "Числа без источника" in text
    assert "— " not in text  # без длинного тире


def test_run_v3_edition_uses_its_own_reports_and_corpus(tmp_path):
    (tmp_path / "docs/v3").mkdir(parents=True)
    (tmp_path / "docs/v4").mkdir(parents=True)
    (tmp_path / "reports/v3").mkdir(parents=True)
    (tmp_path / "docs/v3/a.csv").write_text("кол;значение;ещё\nа;6800000;99\n", encoding="utf-8")
    (tmp_path / "docs/v4/b.csv").write_text("кол;значение\nа;42,5\n", encoding="utf-8")
    (tmp_path / "reports/v3/r.md").write_text(
        "# Отчёт\n\nИсточник docs/v3/a.csv: 6,8 млн т и 99, число 42,5 только в другом корпусе.\n",
        encoding="utf-8",
    )
    out = tmp_path / "docs/v3/cifry_sverka.md"
    res = cs.run(root=tmp_path, out=out, report_glob="reports/v3/*.md",
                 csv_globs=["docs/v3/**/*.csv"], label="публикации 1",
                 corpus_desc="docs/v3/**/*.csv и data/results/*.csv")
    assert res["reports"] == 1
    assert res["csv_files"] == 1             # docs/v4 в корпус публикации 1 не входит
    assert res["in_cited_csv"] == 2          # 6,8 млн и 99 в одной строке CSV
    assert res["no_source"] == 1             # 42,5 нигде в корпусе публикации 1
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# Сверка чисел отчётов публикации 1 с CSV (Т-24)")
    assert "Корпус: docs/v3/**/*.csv" in text
    assert "docs/v4/**/*.csv" not in text


def test_line_values_split_cells_and_text():
    # В4-18 п. 4: соседние целые ячейки не склеиваются в дробь и числа каждой ячейки находятся
    vals = cs.line_values("a,96.5,8121863,50761644")
    assert 8121863.0 in vals and 50761644.0 in vals and 96.5 in vals
    # незакавыченная запятая внутри ячейки: «2,6» берётся и как число строки
    assert 2.6 in cs.line_values("x,2,6,y")


def test_tool_outputs_and_citing_csv_not_in_corpus(tmp_path):
    for name in ("cifry_vyvod.csv", "cifry_x.csv", "citaty_razmetka.csv", "punktuaciya_pravki.csv", "ok.csv"):
        (tmp_path / "docs/v4").mkdir(parents=True, exist_ok=True)
        (tmp_path / "docs/v4" / name).write_text("a\n123456\n", encoding="utf-8")
    files = [f.name for f in cs.corpus_files(tmp_path, ["docs/v4/*.csv"])]
    assert files == ["ok.csv"]


def test_decoy_number_is_not_a_strong_match(tmp_path):
    # Г4-37 п. 2: подставное число x 1,0371 (для целых +1) не засчитывается как сильное совпадение
    (tmp_path / "docs/v4").mkdir(parents=True)
    (tmp_path / "reports/v4").mkdir(parents=True)
    (tmp_path / "docs/v4/t.csv").write_text("k,v,w\nA,5000, 777\n", encoding="utf-8")
    (tmp_path / "reports/v4/r.md").write_text("Налог 5 000 тг и 777 (docs/v4/t.csv).\n", encoding="utf-8")
    n = cs.Number(1, "5 000", 5000.0, 0, 1.0, False, "")
    d = cs.decoy(n)
    assert d.value == 5001.0
    n2 = cs.Number(1, "10,0", 10.0, 1, 1.0, False, "")
    assert cs.decoy(n2).value == 10.4
    res = cs.run(root=tmp_path, out=tmp_path / "o.md", report_glob="reports/v4/*.md", csv_globs=["docs/v4/*.csv"])
    # 5 000 найдено; 5 001 в CSV нет: подставное 5 001 не найдено, класс 100-10 000 ниже 5%, число сверено
    assert res["in_cited_csv"] == 2 and res["shaky"] == 0


def test_same_row_key_required_when_class_false_rate_high(tmp_path):
    # Класс малых чисел: подставные находятся у большинства, тогда сверено только при общем ключе в строке CSV
    (tmp_path / "docs/v4").mkdir(parents=True)
    (tmp_path / "reports/v4").mkdir(parents=True)
    (tmp_path / "docs/v4/t.csv").write_text("s,a,b\n673,12,30\n999,31,13\n", encoding="utf-8")
    (tmp_path / "reports/v4/r.md").write_text(
        "Субъект 673: 12 и 13. Ещё 31, 32.\nФайл docs/v4/t.csv.\n", encoding="utf-8")
    res = cs.run(root=tmp_path, out=tmp_path / "o.md", report_glob="reports/v4/*.md", csv_globs=["docs/v4/*.csv"])
    text = (tmp_path / "o.md").read_text(encoding="utf-8")
    assert "Класс величины" in text and "Совпало, но слабо" in text
    assert res["numbers"] == res["in_cited_csv"] + res["shaky"] + res["only_in_other_csv"] + res["no_source"]


def test_class_with_high_decoy_rate_by_full_rule_is_never_verified(tmp_path):
    # Г4-37 (возврат): контроль подставным числом идёт через итоговое правило целиком (значение и строка CSV).
    # В классе малых чисел подставные (13, 32 и т. д.) проходят то же правило у 5% и более: «сверено» там нет,
    # даже когда у настоящего числа есть общая строка CSV с другим числом отчёта.
    (tmp_path / "docs/v4").mkdir(parents=True)
    (tmp_path / "reports/v4").mkdir(parents=True)
    (tmp_path / "docs/v4/t.csv").write_text("s,a,b,c\n673,12,13,14\n", encoding="utf-8")
    (tmp_path / "reports/v4/r.md").write_text("Субъект 673: 12 и 13 (docs/v4/t.csv).\n", encoding="utf-8")
    res = cs.run(root=tmp_path, out=tmp_path / "o.md", report_glob="reports/v4/*.md", csv_globs=["docs/v4/*.csv"])
    # подставное 13 (12 + 1) стоит в той же строке рядом с 673 и 13: итоговое правило пропускает его, класс не сильный
    assert res["in_cited_csv"] == 0 or res["in_cited_csv"] < res["numbers"]
    text = (tmp_path / "o.md").read_text(encoding="utf-8")
    assert "Подставное прошло итоговое правило" in text and "только «слабо»" in text
