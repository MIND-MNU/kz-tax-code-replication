"""Пункт 11.11: итоговый отчёт раздела содержит каждую находку Н3.2-K из docs/v3/nahodki.md."""
import re
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_all_findings_in_report():
    ids = set(re.findall(r'^## (Н3\.2-\d+)\.', (ROOT / 'docs/v3/nahodki.md').read_text(encoding='utf-8'), re.M))
    rep = (ROOT / 'reports/v3/byremya.md').read_text(encoding='utf-8')
    assert ids and all(i in rep for i in ids)


def test_table_rows_have_six_cells():
    """Г3-53 п. 4: строки Н3.2-30, 33, 34 в таблице из шести столбцов (№, находка, ярлык, норма, цифры, предложение)."""
    rep = (ROOT / 'reports/v3/byremya.md').read_text(encoding='utf-8')
    for n in ('Н3.2-30', 'Н3.2-33', 'Н3.2-34'):
        rows = [l for l in rep.split('\n') if l.startswith(f'| {n} |')]
        assert len(rows) == 1
        assert len(rows[0].strip().strip('|').split(' | ')) == 6, n
