"""Г4-38: схемы НДС на ввоз для 72 кодов БНС (tools/otrasli72.py, docs/v4/impvat/otrasli72.csv)."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import otrasli72 as o  # noqa: E402
from nk.applied.impvat import model  # noqa: E402

ROWS = list(csv.DictReader((ROOT / "docs/v4/impvat/otrasli72.csv").open(encoding="utf-8")))


def test_sum_import_and_vat():
    assert len(ROWS) == 72
    imp = sum(float(r["импорт_промеж_тыс_тг"]) for r in ROWS)
    assert round(imp / 1e6, 1) == 12743.0
    assert round(sum(int(r["ввозной_НДС_тг"]) for r in ROWS) / 1e9, 1) == 2038.9
    assert round(sum(float(r["импорт_промеж_тыс_тг"]) for r in ROWS if r["код_БНС"] not in ("10", "21", "23", "26", "27", "28", "29", "30")) / 1e6, 1) == 11222.5


def test_weights_sum_to_one():
    for r in ROWS:
        s = float(r["вес_ЕАЭС"]) + float(r["вес_экспорт_3с"]) + float(r["вес_внутри_3с"]) + float(r["вес_без_зачёта"])
        assert abs(s - 1) < 3e-4, r["код_БНС"]


def test_non_payers_loss_is_full_vat_and_no_freeze():
    for r in ROWS:
        if r["код_БНС"] in ("84", "85", "86"):
            assert int(r["безвозвратно_тг"]) == int(r["ввозной_НДС_тг"])
            assert int(r["заморожено_тг"]) == 0 and r["место_по_заморозке"] == ""
        else:
            assert int(r["безвозвратно_тг"]) == 0


def test_days_from_core_schemes():
    d = {s: model.run(s, model.Params(value=1e9))["дни"] for s in ("raw_3c_domestic", "raw_3c_export", "eaeu_cash")}
    assert d == {"raw_3c_domestic": 104, "raw_3c_export": 171, "eaeu_cash": 66}
    r = next(x for x in ROWS if x["код_БНС"] == "06")
    sh = float(r["export_share"])
    mixed = model.run("raw_3c_export", model.Params(value=1e9, export_share=sh, constant=sh >= 0.7))["дни"]
    expect = float(r["вес_ЕАЭС"]) * 66 + (1 - float(r["вес_ЕАЭС"])) * mixed  # Г4-53: ядро целой партией, не линейная смесь 171 и 104
    assert abs(float(r["дни_средние"]) - expect) < 0.2


def test_ranking_monotone_and_oil_first():
    live = sorted((r for r in ROWS if r["место_по_заморозке"]), key=lambda r: int(r["место_по_заморозке"]))
    assert len(live) == 68 and live[0]["код_БНС"] == "06"
    fz = [int(r["заморожено_тг"]) for r in live]
    assert fz == sorted(fz, reverse=True)


def test_every_product_row_used_once():
    sh, used, prods = o.shares()
    assert len(sh) == 72 and len(used) == len(prods)


def test_g4_53_mixed_export_share_days_and_cost_consistent():
    """Г4-53 п. 2: при s = 0,3 зачтённая часть заморожена до нетто-платежа, превышение до возврата; дни и цена денег согласованы."""
    from nk.applied.impvat import model
    from datetime import timedelta
    p = model.Params(value=1e9, rate=0.16, export_share=0.3, constant=False)
    r = model.run("raw_3c_export", p)
    vat = 1e9 * p.vat_import_rate
    assert 104 < r["дни"] < 171
    # цена денег = НДС x ставка x дни / 365, если возврат вся часть превышения без переноса
    assert abs(r["цена_денег_тг"] - vat * 0.16 * r["дни"] / 365) < 1.0
    full = model.run("raw_3c_export", model.Params(value=1e9, rate=0.16, export_share=1.0))
    assert full["дни"] == 171 and model.run("raw_3c_export", model.Params(value=1e9, rate=0.16, export_share=0.0, constant=False))["дни"] == 104
