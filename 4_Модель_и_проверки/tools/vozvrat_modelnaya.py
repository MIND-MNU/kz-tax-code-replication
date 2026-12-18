#!/usr/bin/env python3
"""Г4-39: модельная оценка возврата НДС по группам экспортёров (модель, не факт).

Доля экспорта export_share = Export of goods and services / General demand (ресурсы по ценам покупателей) по продуктам
таблицы «Использование» БНС за 2023 (docs/v4/impvat/sut2023_bns.xlsx, лист «2.», столбцы 85 и 87 листа, 0-based 84 и 86).
Группы по коду продукции: 06 (нефть и газ), 07 (металлические руды), 20 (химия, коды 201-206), 24 (основные металлы).
Расчёт: ядро nk/applied/impvat/model.py, схема raw_3c_export на ввозной НДС 1 млрд тг (стоимость 6,25 млрд при 16%),
общий (ст. 128 п. 5, 55 рабочих дней) и упрощённый (ст. 127, 15 рабочих дней) порядок. Допущения модели: наценка 30%,
цена денег 16% (docs/v4/impvat/dopushcheniya.csv). Вывод: docs/v4/impvat/vozvrat_modelnaya.csv.
Запуск: python3 tools/vozvrat_modelnaya.py
"""
import csv
import pathlib
import sys
from dataclasses import replace

import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nk.applied.impvat import model  # noqa: E402

SRC = ROOT / "docs/v4/impvat/sut2023_bns.xlsx"
OUT = ROOT / "docs/v4/impvat/vozvrat_modelnaya.csv"
EXPORT_COL = 84
TOTAL_COL = 86
GROUPS = {"06": ("нефть и газ", ("06",)), "07": ("металлические руды", ("07",)),
          "20": ("химия", ("201", "202", "203", "204", "205", "206")), "24": ("основные металлы", ("24",))}
VAT_1BN = 1_000_000_000.0
CONSTANT_SHARE = 0.7      # НК ст. 126 п. 2 пп. 2): постоянная реализация по нулевой ставке, доля не менее 70% (Г4-56 п. 1)
SIMPLIFIED_SHARE = 0.5    # НК ст. 127 п. 2 пп. 2): доля нулевых оборотов не менее 50%; иначе только на налоговом мониторинге, пп. 1) (Г4-56 п. 2, Р4.2-1 чтение Б)


def export_shares(src=SRC):
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    rows = list(wb["2."].iter_rows(values_only=True))
    out = {}
    for g, (name, codes) in GROUPS.items():
        exp = tot = 0.0
        found = []
        for r in rows[7:134]:
            code = str(r[1]).strip()
            if code in codes:
                exp += r[EXPORT_COL] or 0
                tot += r[TOTAL_COL] or 0
                found.append(code)
        assert sorted(found) == sorted(codes), (g, found)
        out[g] = (name, exp, tot, exp / tot)
    return out


def main(src=SRC, out=OUT):
    base = model.Params(value=VAT_1BN / model.RATE_STD if hasattr(model, "RATE_STD") else VAT_1BN / 0.16)
    rows = []
    for g, (name, exp, tot, share) in export_shares(src).items():
        for simp in (False, True):
            r = model.run("raw_3c_export", replace(base, export_share=round(share, 4), simplified=simp, constant=share >= CONSTANT_SHARE))
            rows.append([g, name, exp, tot, round(share, 4), "упрощённый (ст. 127)" if simp else "общий (ст. 128 п. 5)",
                         "да" if share >= CONSTANT_SHARE else "нет (ст. 126 п. 2 пп. 2), п. 1 пп. 2))",
                         "по пп. 2) доля не менее 50%" if share >= SIMPLIFIED_SHARE else "только налоговый мониторинг (ст. 127 п. 2 пп. 1))",
                         round(r["НДС_импорта"]), round(r["возврат"]), round(r["переносится"]), r["дата_возврата_или_нетто"],
                         r["дни"], round(r["цена_денег_тг"])])
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["код", "группа", "экспорт_тыс_тг", "ресурсы_тыс_тг", "export_share", "порядок", "постоянная_реализация", "право_на_упрощённый", "ввозной_НДС_тг",
                    "возврат_тг", "переносится_тг", "дата_возврата", "дни_от_уплаты", "цена_денег_тг"])
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    for r in main():
        print(r)
