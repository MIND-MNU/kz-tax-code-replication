"""Б3-101 п. 1: в закоммиченном data/results/v3_krivye_obryvy.csv есть столбцы units_near и units_near_base_before."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_krivye_obryvy_stolbcy():
    with open(ROOT / 'data/results/v3_krivye_obryvy.csv', encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh))
    assert rows
    assert {'units_near', 'units_near_base_before'} <= set(rows[0])
    near = {r['kind']: (r['units_near'], r['units_near_base_before']) for r in rows}
    assert near['self_employed'] == ('82', '38')
    assert near['too_simplified'] == ('0', '0')
