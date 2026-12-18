"""В3-12: таблица развилок с переключателем (scripts/svoystva_tablica_v3.py) согласована с реестром."""
import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import svoystva_tablica_v3 as S  # noqa: E402


def test_table_has_row_per_registry_entry():
    reg = list(csv.DictReader((ROOT / 'docs/v3/perekljuchateli.csv').open(encoding='utf-8')))
    rows = S.build()
    assert len(rows) == len(reg) == 142
    assert {r['ветка B в тестах'] for r in rows} <= {'да', 'нет', 'нет данных'}


def test_committed_table_matches_generator():
    got = list(csv.DictReader((ROOT / 'docs/v3/svoystva_tablica.csv').open(encoding='utf-8')))
    assert got == S.build()
