"""Тесты tools/razmetka_citaty.py и docs/v4/citaty_razmetka.md (Т-21 PLAN4.md)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import razmetka_citaty as rz  # noqa: E402

OUT_MD = os.path.join(ROOT, "docs", "v4", "citaty_razmetka.md")


def _rows():
    return rz.build()


def test_135_rows_and_codes():
    rows = _rows()
    assert len(rows) == 135
    assert {r[3] for r in rows} <= set(rz.CODES)


def test_every_quote_has_nearest_text_and_divergence():
    for name, line, frag, code, yo, note in _rows():
        if code == "Ц":
            assert "Ближайший текст:" in note, f"нет примечания: {name}:{line} {frag}"
            assert "Расхождение:" in note, f"нет расхождения: {name}:{line} {frag}"


def test_every_note_matches_a_row():
    """Каждое примечание из NOTES должно попасть в строку таблицы (иначе опечатка в подстроке)."""
    rows = _rows()
    for n_file, n_line, sub, _, _ in rz.NOTES:
        hit = [r for r in rows if r[0] == n_file and r[1] == n_line and sub in r[2]]
        assert hit, f"примечание не привязано: {n_file}:{n_line} «{sub}»"


def test_law_quote_matches_after_yo():
    """Ст. 510 совпадает дословно с точностью до ё: это проверка, что ё-нормализация работает."""
    rows = _rows()
    row = [r for r in rows if r[0] == "docs/v4/nahodki.md" and r[1] == 199][0]
    assert row[4] == "да"


def test_output_file_matches_script():
    assert os.path.exists(OUT_MD)
    with open(OUT_MD, encoding="utf8") as f:
        text = f.read()
    table = [ln for ln in text.splitlines() if ln.startswith("| ") and ln.split("|")[1].strip().isdigit()]
    assert len(table) == 135
    assert "Итого: 135 строк. Ц: 14. Т: 51. С: 70." in text
