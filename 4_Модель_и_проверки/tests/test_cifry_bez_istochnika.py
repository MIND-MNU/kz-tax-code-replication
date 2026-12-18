"""Тесты П-2: числа публикации 1 без источника (tools/cifry_bez_istochnika.py)."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cifry_bez_istochnika as cb  # noqa: E402
import cifry_sverka as cs  # noqa: E402


def test_derive_sum_product_share():
    ops = [(100.0, "a"), (200.0, "b"), (0.05, "5%")]
    assert cb.derive(300.0, 0.5, ops, False, 300.0)
    assert cb.derive(10.0, 0.5, ops, False, 10.0)  # 200 x 5%
    assert cb.derive(2.0, 0.005, ops, False, 2.0)  # 200 / 100


def test_fragment_restored():
    line = "R = 300 млн: 14 357 688 -> -24 042 312, ещё"
    n = cs.Number(1, "042 312", 42312.0, 0, 1.0, False, line)
    full = cb.full_number(n, line)
    assert full is not None and full.text == "24 042 312" and full.value == 24042312.0


def test_date_and_form_code_are_not_data():
    n = cs.Number(1, "25.02", 25.02, 2, 1.0, False, "")
    assert cb.is_not_data(n, "расчёт до 15 февраля, ст. 596 п. 1, и 4 платежа 25.02, 25.05") is not None


def test_csv_complete_and_consistent():
    rows = list(csv.DictReader((ROOT / "docs/v3/cifry_bez_istochnika.csv").open(encoding="utf-8")))
    first = [r for r in rows if r["отчёт"] in {f"{n}.md" for n in cb.HALF}]
    second = [r for r in rows if r["отчёт"] in {f"{n}.md" for n in cb.HALF2}]
    assert len(first) == 253          # исполнитель 4
    assert len(second) == 174         # исполнитель 6 (в Т-24 было 192: одно число-фрагмент разобрано на два)
    assert len(rows) == len(first) + len(second)
    assert not set(cb.HALF) & set(cb.HALF2)
    assert all(r["статус"] for r in rows)
    assert all((ROOT / "reports/v3" / r["отчёт"]).exists() for r in rows)


def test_column_sums_find_whole_column_total(tmp_path):
    """В4-22: число, равное сумме столбца CSV, выводится как «сумма столбца», подставное число рядом не находится."""
    d = tmp_path / "docs"
    d.mkdir()
    (d / "t.csv").write_text("id,fond\n1,100000\n2,250000\n3,-5000\n", encoding="utf-8")
    idx = cb.column_sums(tmp_path, ["docs/t.csv"])
    assert "docs/t.csv: fond (сумма)" in idx[345000]
    assert "docs/t.csv: fond (сумма положительных)" in idx[350000]
    assert 345000 + 37 not in idx


def test_text_index_ignores_md_and_json(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "audit.md").write_text("число 123456789", encoding="utf-8")
    (tmp_path / "docs" / "v.json").write_text('{"a": 123456789}', encoding="utf-8")
    (tmp_path / "docs" / "d.csv").write_text("a\n987654321\n", encoding="utf-8")
    idx = cb.build_text_index(tmp_path)
    assert "123456789" not in idx and "987654321" in idx


def test_py_index_counts_only_executable_numbers(tmp_path):
    """П-2 (аудитор 4, запуск 21): число в docstring, комментарии и строке не источник; присваивание, assert и аргумент источник."""
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "m.py").write_text(
        '"""Пункт 11.42, итого 17679291."""\n# комментарий 22222222\nS = "строка 33333333"\nX = 44444444\n'
        'assert f(1) == 55_555_555\ng(66666666.5)\n', encoding="utf-8")
    idx = cb.build_text_index(tmp_path)
    assert "17679291" not in idx and "22222222" not in idx and "33333333" not in idx and "11.42" not in idx
    assert "44444444" in idx and "55555555" in idx and "66666666.5" in idx


def test_scenario_label_not_added_to_value():
    """Метка сценария «9%» не складывается с величиной: «9% + 4% + 34,79» не вывод, «9% + 4%» (проценты с процентами) вывод."""
    assert cb.mixed_kinds("9% + 4% + 34,79")
    assert not cb.mixed_kinds("9% + 4%")
    assert not cb.mixed_kinds("100 + 200")
    ops = [(0.09, "9%"), (0.04, "4%"), (34.79, "34,79")]
    assert cb.derive(34.92, 0.005, ops, False, 34.92) == []


def test_audit_csv_and_own_test_are_not_sources(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "audit4_p2.csv").write_text("a\n987654321\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_cifry_bez_istochnika.py").write_text("X = 123456789\n", encoding="utf-8")
    idx = cb.build_text_index(tmp_path)
    assert "987654321" not in idx and "123456789" not in idx


def test_nahodki_registry_is_in_v3_sverka_and_p2_listing():
    """Г4-63: реестр находок docs/v3/nahodki.md входит в сверку v3 и его числа без сильного источника разобраны отдельным перечнем."""
    assert "docs/v3/nahodki.md" in cs.V3_REPORT_GLOB
    rows = list(csv.DictReader((ROOT / "docs/v3/cifry_bez_istochnika_nahodki.csv").open(encoding="utf-8")))
    assert len(rows) > 1000    # числа без источника и только в другом CSV (на момент Г4-63: 652 + 463; реестр растёт)
    assert all(r["отчёт"] == "nahodki.md" and r["статус"] for r in rows)
    assert "nahodki.md |" in (ROOT / "docs/v3/cifry_sverka.md").read_text(encoding="utf-8")
