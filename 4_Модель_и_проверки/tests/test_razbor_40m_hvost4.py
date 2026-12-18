"""11.40м-хвост, запуск 13: оценочные пометки nk ст. 329-729, Н3.5-53 (5 МРП на единицу рекламного товара)."""
import csv

from nk.ipn.non_income import advert_gift_taxable
from nk.nds.turnover import is_not_sale_453

R = "docs/v3/opredelennost_model_razbor.csv"
COL = "итог (источник: модель, проверено по sources/nk)"
TAG = "11.40м-хвост, оценочное, запуск 13"


def _rows():
    return [r for r in csv.DictReader(open(R, encoding="utf8")) if TAG in r["сверка с реестрами"]]


def test_rows_all_resolved():
    rows = _rows()
    assert len(rows) == 69
    assert all(r[COL].split(":")[0] in ("отклонено", "принята в Н3.5-53") and len(r[COL]) > 60 for r in rows)
    assert sum(r[COL].startswith("принята") for r in rows) == 2


def test_quotes_exist():
    for r in _rows():
        t = open(f"sources/nk/st_{int(r['статья']):04d}.txt", encoding="utf8").read().replace("\n", " ")
        q = r["пункт"] and r["суть пометки"].strip("«»")[:30]
        assert q in t, (r["статья"], q)


def test_n35_53_cliff():
    mrp = 4325.0
    assert 5 * mrp == 21625
    assert is_not_sale_453("ad_goods_gift", unit_value=21625) is True
    assert is_not_sale_453("ad_goods_gift", unit_value=21626) is False
    assert advert_gift_taxable(21625, 1) == 0.0
    assert advert_gift_taxable(21626, 1) == 21626
    assert round(21626 * 0.16, 2) == 3460.16 and round(21626 * 0.10, 2) == 2162.60
    assert round(3460.16 + 2162.60, 2) == 5622.76
    assert 30000 * 0.16 == 4800
