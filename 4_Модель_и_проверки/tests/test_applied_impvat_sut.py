"""Проверка выгрузки долей импорта по отраслям (БНС, таблицы «Ресурсы-Использование» 2023).

Числа берутся из docs/v4/impvat/sut2023_dolya.csv, который строит tools/sut2023_import_dolya.py из
docs/v4/impvat/sut2023_bns.xlsx. Итоги листа «7.» (строка 135 «Total», колонка «Use of products by industry»)
и «2.» сверены по тексту таблицы: 12 743 004 640 и 73 442 173 670 тыс. тг.
"""
import csv
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV = ROOT / "docs/v4/impvat/sut2023_dolya.csv"


def _rows():
    with open(CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_72_otrasli_kak_v_tablice_bns():
    rows = _rows()
    assert len(rows) == 72
    assert len({r["код_отрасли"] for r in rows}) == 72


def test_summa_importa_sovpadaet_s_itogom_listа_7():
    # Итог «Use of products by industry» по импортной продукции, тыс. тг (лист «7.», строка 135)
    total = sum(int(r["импорт_промеж_тыс_тг"]) for r in _rows())
    assert total == 12_743_004_640


def test_summa_promezhutochnogo_sovpadaet_s_itogom_listа_2():
    # Итог промежуточного потребления всех товаров, тыс. тг (лист «2.», строка 135, колонки отраслей)
    total = sum(int(r["промеж_всего_тыс_тг"]) for r in _rows())
    assert total == 73_442_173_670


def test_dolya_importa_v_promezhutochnom_v_predelah_0_1():
    for r in _rows():
        if r["доля_импорта_в_промеж"]:
            d = float(r["доля_импорта_в_промеж"])
            assert 0 <= d <= 1, r["код_отрасли"]


def test_farma_otrasl_21_dolya_importa_v_promezhutochnom():
    # Отрасль 21 (производство базовых фармпрепаратов) как потребитель: импорт 48 864 669 из 87 418 659 тыс. тг
    # (лист «7.» и лист «2.», колонка отрасли 21). Доля 0,559.
    row = next(r for r in _rows() if r["код_отрасли"] == "21")
    assert int(row["импорт_промеж_тыс_тг"]) == 48_864_669
    assert int(row["промеж_всего_тыс_тг"]) == 87_418_659
    assert abs(float(row["доля_импорта_в_промеж"]) - 0.559) < 0.0005
