"""Г4-39: модельная оценка возврата НДС по группам экспортёров (tools/vozvrat_modelnaya.py)."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import vozvrat_modelnaya as vm  # noqa: E402


def test_export_shares_from_bns_table():
    sh = vm.export_shares()
    assert round(sh["06"][3], 4) == 0.9825
    assert round(sh["24"][3], 4) == 0.3561
    assert round(sh["07"][3], 4) == 0.2349
    assert round(sh["20"][3], 4) == 0.1785


def test_csv_matches_core_and_simplified_is_faster():
    rows = list(csv.DictReader((ROOT / "docs/v4/impvat/vozvrat_modelnaya.csv").open(encoding="utf-8")))
    assert len(rows) == 8
    by = {(r["код"], r["порядок"].split()[0]): r for r in rows}
    # Г4-53: «дни» это средневзвешенный по сумме НДС срок (зачтённая часть 104 дня до нетто-платежа, возврат 171 или 115 дней),
    # поэтому число дробное; у химии (20) превышения нет, весь НДС зачтён, срок 104 дня при любом порядке.
    for g in ("06", "07", "24"):
        assert float(by[(g, "упрощённый")]["дни_от_уплаты"]) < float(by[(g, "общий")]["дни_от_уплаты"])
        assert int(by[(g, "упрощённый")]["цена_денег_тг"]) < int(by[(g, "общий")]["цена_денег_тг"])
    assert float(by[("20", "упрощённый")]["дни_от_уплаты"]) == float(by[("20", "общий")]["дни_от_уплаты"]) == 104
    assert int(by[("06", "общий")]["возврат_тг"]) == 977_250_000
    assert int(by[("20", "общий")]["возврат_тг"]) == 0


def test_csv_days_and_cost_are_weighted_over_whole_vat():
    """Г4-53 (docs/v4/audit4.md): зачтённая часть заморожена до нетто-платежа 25.05.2026 (104 дня от выпуска 10.02.2026, НК ст. 506 пп. 1)),
    возвращаемая до срока возврата: 31.07.2026 (171 день, ст. 128 п. 5) или 05.06.2026 (115 дней, ст. 127 п. 4). Пересчёт строки CSV руками."""
    rows = list(csv.DictReader((ROOT / "docs/v4/impvat/vozvrat_modelnaya.csv").open(encoding="utf-8")))
    for r in rows:
        vat, refund, carried = int(r["ввозной_НДС_тг"]), int(r["возврат_тг"]), int(r["переносится_тг"])
        assert carried == 0
        back = 115 if r["порядок"].startswith("упрощённый") else 171
        assert r["дата_возврата"] == ("2026-06-05" if back == 115 else "2026-07-31")
        netted = vat - refund
        days = (netted * 104 + refund * back) / vat
        cost = (netted * 104 + refund * back) * 0.16 / 365
        assert abs(float(r["дни_от_уплаты"]) - days) < 1e-9
        assert abs(int(r["цена_денег_тг"]) - cost) <= 0.5 + 1e-6
    by = {(r["код"], r["порядок"].split()[0]): r for r in rows}
    assert int(by[("20", "общий")]["цена_денег_тг"]) == 45_589_041      # 1 млрд x 16% x 104 / 365
    assert int(by[("06", "общий")]["цена_денег_тг"]) == 74_290_740


def test_committed_csv_equals_rebuild(tmp_path):
    """К-4: закоммиченный файл не отстаёт от ядра: пересборка во временную папку совпадает побайтно."""
    out = tmp_path / "vozvrat_modelnaya.csv"
    vm.main(out=out)
    assert out.read_bytes() == (ROOT / "docs/v4/impvat/vozvrat_modelnaya.csv").read_bytes()
