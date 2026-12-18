"""Т-11: docs/v4/web/data.json собирается из файлов этапа 12 без пересчёта цифр."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_web_data_v4 as mwd  # noqa: E402

DATA = ROOT / "docs" / "v4" / "web" / "data.json"


def _committed():
    return json.loads(DATA.read_text(encoding="utf-8"))


def test_data_json_matches_build():
    # Если файлы этапа 12 поменялись, data.json нужно пересобрать: python3 tools/make_web_data_v4.py
    assert _committed() == mwd.build()


def test_nahodki_count_matches_headings():
    text = (ROOT / mwd.NAHODKI).read_text(encoding="utf-8")
    headings = [ln for ln in text.splitlines() if ln.startswith("## Н4.")]
    d = _committed()["nahodki"]
    assert d["count"] == len(headings) == len(d["items"])
    assert all(i["id"].startswith("Н4.") and i["zagolovok"] for i in d["items"])


def test_nahodki_norm_present_for_all():
    # Строка «Норма:» есть у каждой находки (у T7-1 и T7-2 нет строки «Тип:», это поле пустое).
    items = _committed()["nahodki"]["items"]
    missing = [i["id"] for i in items if not i["norma"]]
    assert missing == [], missing


def test_csv_blocks_are_verbatim():
    blocks = _committed()["blocks"]
    for key, rel, _title in mwd.CSV_BLOCKS:
        with (ROOT / rel).open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert blocks[key]["count"] == len(rows) == len(blocks[key]["rows"])
        assert blocks[key]["rows"] == rows
        assert blocks[key]["file"] == rel


def test_numbers_stay_strings():
    # Цифры из CSV не переводятся в числа: округление и потеря нулей не допускаются.
    rows = _committed()["blocks"]["zerno_nds_vozvrat"]["rows"]
    assert all(isinstance(v, str) for r in rows for v in r.values())


def test_known_value_from_source():
    row = [r for r in _committed()["blocks"]["zerno_nds_vozvrat"]["rows"]
           if r["участник"].startswith("2 трейдер")][0]
    assert row["к_возврату_тг_т"] == "3200.0"
