"""12.V8: построчные ставки G25FE30523M (Аягоз, решение 26.11.2025 № 30/523-VIII) сверены с текстом решения.

Каждая пара «название населённого пункта + процент» в тексте решения (строка с «+NN» или «-NN») должна быть
в docs/v4/maslihaty_gfe30523m_stavki.csv с тем же процентом и номером строки текста; и наоборот.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "sources" / "v4" / "maslihaty" / "G25FE30523M.txt"
CSV = ROOT / "docs" / "v4" / "maslihaty_gfe30523m_stavki.csv"


def _text_pairs():
    lines = TEXT.read_text(encoding="utf-8").split("\n")
    pairs = []
    for k in range(1, len(lines)):
        if re.fullmatch(r"[+-]\d+", lines[k].strip()):
            pairs.append((k + 1, lines[k - 1].strip(), int(lines[k].strip())))
    return pairs


def _csv_rows():
    with CSV.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_counts_match():
    assert len(_text_pairs()) == len(_csv_rows()) == 80


def test_every_text_value_in_csv():
    by_line = {}
    for r in _csv_rows():
        by_line.setdefault(int(r["строка_текста"]), []).append(r)
    for ln, name, val in _text_pairs():
        rows = by_line.get(ln)
        assert rows, f"строка {ln} ({name}) не выгружена в CSV"
        for r in rows:
            assert int(r["процент"]) == val, f"строка {ln}: текст {val}, CSV {r['процент']}"
            assert r["наименование"] == name, f"строка {ln}: название «{name}» не совпадает с CSV"


def test_every_csv_row_in_text():
    text_lines = {ln for ln, _, _ in _text_pairs()}
    for r in _csv_rows():
        assert int(r["строка_текста"]) in text_lines, r["наименование"]
