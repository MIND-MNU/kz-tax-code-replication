"""Доли импорта по отраслям из таблиц «Ресурсы-Использование» БНС за 2023 год.

Вход: docs/v4/impvat/sut2023_bns.xlsx (stat.gov.kz/api/iblock/element/252511/file/en/, получен 08.12.2026).
Выход: docs/v4/impvat/sut2023_dolya.csv. Листы: «1.» (выпуск, ресурсы по основным ценам),
«2.» (использование всего), «7.» (использование импортной продукции). Строка 135 = «Total».
Колонки отраслей 3..74 (0-based), промежуточное потребление = колонки 3..74, итог по строке 135.
Единицы: тысячи тенге.
"""
import csv
import pathlib
import sys

import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/v4/impvat/sut2023_bns.xlsx"
OUT = ROOT / "docs/v4/impvat/sut2023_dolya.csv"
TOTAL_ROW = 134  # 0-based, строка 135 листа
IND = range(3, 75)


def main(src=SRC, out=OUT):
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    r1 = list(wb["1."].iter_rows(values_only=True))
    r2 = list(wb["2."].iter_rows(values_only=True))
    r7 = list(wb["7."].iter_rows(values_only=True))
    hdr = r7[5]
    assert str(r7[TOTAL_ROW][2]).strip() == "Total", "строка итога не найдена"
    rows = []
    for j in IND:
        code = str(hdr[j]).strip()
        imp = r7[TOTAL_ROW][j] or 0
        tot = r2[TOTAL_ROW][j] or 0
        out_v = sum((r[j] or 0) for r in r1[7:TOTAL_ROW])
        rows.append([code, imp, tot, round(imp / tot, 4) if tot else "",
                     out_v, round(imp / out_v, 4) if out_v else ""])
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["код_отрасли", "импорт_промеж_тыс_тг", "промеж_всего_тыс_тг",
                    "доля_импорта_в_промеж", "выпуск_тыс_тг", "импорт_промеж_к_выпуску"])
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    res = main(*(pathlib.Path(a) for a in sys.argv[1:3]))
    print(len(res), "строк")
