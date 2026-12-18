"""Число заголовков находок этапа 11 не уменьшается без пометки «СНЯТА» (А3-11)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_HEADINGS = 74


def test_nahodki_v3_headings_not_lost():
    text = (ROOT / 'docs/v3/nahodki.md').read_text(encoding='utf-8')
    heads = re.findall(r'^## (Н3\.\d+-\d+)\.', text, flags=re.M)
    assert len(heads) == len(set(heads)), 'повтор номера находки'
    assert 'Н3.3-2' in heads
    assert len(heads) >= MIN_HEADINGS, f'заголовков {len(heads)}, было не меньше {MIN_HEADINGS}; снятая находка остаётся с пометкой «СНЯТА»'
