"""А4-61 п. 3 (аудит 1, пачка 131): строки 469, 470 и 2460 docs/v3/opredelennost_model_razbor.csv, развилка Р2-3-29."""
import csv
import re
from pathlib import Path

from nk.nonres.pe import fixed_place_pe
from nk.nonres.pe_tax import pe_total_burden

ROOT = Path(__file__).resolve().parents[1]
COL = "итог (источник: модель, проверено по sources/nk)"


def _rows():
    with open(ROOT / "docs/v3/opredelennost_model_razbor.csv", encoding="utf8") as f:
        return list(csv.reader(f))


def _src(*names):
    return " ".join(re.sub(r"\s+", " ", (ROOT / n).read_text(encoding="utf8")) for n in names)


def _quotes_ok(text, *names):
    src = _src(*names)
    qs = re.findall(r"«([^»]+)»", text)
    assert qs
    for q in qs:
        assert re.sub(r"\s+", " ", q) in src, q


def test_469_470_otkloneny_po_st129_p5():
    rows = _rows()
    for n, art in ((469, "125"), (470, "129")):
        r = rows[n - 1]
        assert r[1] == art and r[6].startswith("отклонено (А4-61 п. 3")
        assert "ст. 129 п. 5" in r[6] and "промышленные здания и склады" in r[6] and "строкой 2075" in r[6]
        assert "в НК не определено" not in r[6]
        _quotes_ok(r[6], "sources/nk/st_0129.txt", "sources/nk/st_0125.txt", "sources/nk2025_kaz.txt")
    # норма на двух языках: склад назван прямо
    assert "1) промышленные здания и склады;" in (ROOT / "sources/nk/st_0129.txt").read_text(encoding="utf8")
    assert "1) өнеркәсіптік ғимараттар мен қоймалар;" in (ROOT / "sources/nk2025_kaz.txt").read_text(encoding="utf8")


def test_2460_prinyato_s_primerom_i_razvilkoi():
    r = _rows()[2460 - 1]
    assert r[1] == "227" and r[2] == "п. 2" and r[6].startswith("принято (слабая неопределённость, А4-61 п. 3")
    assert "вне волны" not in r[6].split("прежнее отклонение снято")[0]
    assert "Р2-3-29" in r[6] and "3 200 000" in r[6]
    _quotes_ok(r[6], "sources/nk/st_0227.txt", "sources/nk/st_0228.txt", "sources/nk2025_kaz.txt")
    assert "## Р2-3-29." in (ROOT / "docs/v2/razvilki.md").read_text(encoding="utf8")


def test_primer_kazhdoi_vetvyu():
    # вариант А: по каждой выставке 6 дней, постоянного учреждения нет; вариант Б: 6 + 6 = 12 дней, есть
    a = fixed_place_pe(exhibition_goods_sale_days=6)
    b = fixed_place_pe(exhibition_goods_sale_days=6 + 6)
    assert (a, b) == (False, True)
    assert fixed_place_pe(exhibition_goods_sale_days=10) is False      # ровно 10 дней: не «более»
    tax = pe_total_burden(10_000_000)
    assert tax == 3_200_000
    assert (tax if b else 0) - (tax if a else 0) == 3_200_000
