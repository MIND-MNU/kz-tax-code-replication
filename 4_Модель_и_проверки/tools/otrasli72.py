#!/usr/bin/env python3
"""Г4-38 п. 1-2 (12.2в): схемы НДС на ввоз для всех 72 кодов БНС по норме и таблица заморозки.

Вход: docs/v4/impvat/sut2023_dolya.csv (импорт промежуточного потребления, тыс. тг, 2023) и лист «2.» таблицы БНС
docs/v4/impvat/sut2023_bns.xlsx (экспорт и ресурсы по продуктам). Налог и сроки считает ядро nk/applied/impvat/model.py.

Правило по умолчанию (по норме, не решением владельца):
 - ввоз из третьих стран: НДС 16% (НК ст. 503 п. 1), уплата при выпуске (ст. 506 пп. 2)), зачёт ст. 481 п. 2 пп. 1);
   часть, идущая на внутренний рынок: схема raw_3c_domestic; часть, идущая на экспорт (нулевая ставка, ст. 503 п. 4): raw_3c_export,
   доля export_share = экспорт / ресурсы по продуктам этой отрасли (лист «2.»);
 - ввоз из ЕАЭС: схема eaeu_cash (ст. 530);
 - доля ЕАЭС во ввозе 32,6% (19 469,8 / 59 787,3 млн долл. США, 2024, docs/v4/istochniki.csv, источник не сверен): допущение, по отраслям данных нет.
Исключения: 84-86 (no_credit, НК ст. 480 п. 1: зачёт только при использовании в облагаемом обороте; для отраслей, чья реализация
освобождена или не есть оборот, ввозной НДС безвозвратен). Остальные исключения (05-09, ст. 479, ст. 508) только оговорены,
см. docs/v4/impvat/dopushcheniya.csv.
Запуск: python3 tools/otrasli72.py
"""
import csv
import pathlib
import sys

import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nk.applied.impvat import model  # noqa: E402

DOLYA = ROOT / "docs/v4/impvat/sut2023_dolya.csv"
BNS = ROOT / "docs/v4/impvat/sut2023_bns.xlsx"
OUT = ROOT / "docs/v4/impvat/otrasli72.csv"
EAEU_SHARE = 19469.8 / 59787.3  # допущение, 0,3257
RATE = 0.16
EXPORT_COL, TOTAL_COL = 84, 86
NON_PAYERS = {"84", "85", "86"}
GROUP = {"05": "добыча", "06": "добыча", "07": "добыча", "08": "добыча", "09": "добыча", "45": "торговля", "46": "торговля",
         "47": "торговля", "84": "госуправление, образование, здравоохранение", "85": "госуправление, образование, здравоохранение",
         "86": "госуправление, образование, здравоохранение"}


def product_prefix(industry: str):
    """Коды продуктов листа «2.», относящиеся к отрасли (по префиксу кода и диапазонам заголовка)."""
    if industry == "58-63 except 61":
        return ["58", "59", "60", "62", "63"]
    if industry == "36-39":
        return ["36", "37", "38", "39"]
    if industry == "90-93":
        return ["90", "91", "92", "93"]
    if industry == "94-96":
        return ["94", "95", "96"]
    return [industry]


def shares():
    wb = openpyxl.load_workbook(BNS, read_only=True, data_only=True)
    rows = list(wb["2."].iter_rows(values_only=True))[7:134]
    prods = [(str(r[1]).strip(), r[EXPORT_COL] or 0, r[TOTAL_COL] or 0) for r in rows if r[1] is not None]
    hdr = [str(h).strip() for h in list(wb["2."].iter_rows(values_only=True))[5][3:75]]
    used = {}
    out = {}
    for ind in hdr:
        pref = product_prefix(ind)
        exp = tot = 0.0
        for code, e, t in prods:
            if any(code == p or (len(p) == 2 and code.startswith(p) and len(code) == 3) for p in pref):
                exp += e
                tot += t
                used[code] = used.get(code, 0) + 1
        out[ind] = (exp, tot)
    assert all(v == 1 for v in used.values()), used
    return out, used, [p[0] for p in prods]


def unit_mixed(share):
    """Г4-53: третьи страны для отрасли с долей экспорта share: одна партия по ядру, зачтённая часть до нетто-платежа, превышение до возврата (НК ст. 125 п. 1, ст. 126 п. 1, 2), постоянная реализация при доле не менее 0,7."""
    return model.run("raw_3c_export", model.Params(value=1e9, rate=RATE, export_share=share, constant=share >= 0.7))


def unit(scheme):
    """Одна партия со стоимостью 1 млрд тг без НДС: НДС 160 млн, дни, цена денег, потеря. Параметры ядра по умолчанию."""
    return model.run(scheme, model.Params(value=1e9, rate=RATE, export_share=1.0 if scheme == "raw_3c_export" else 1.0))


def build():
    sh, used, prods = shares()
    assert sorted(used) == sorted(c for c in prods if c in used) and len(used) == len(prods), (set(prods) - set(used))
    units = {s: unit(s) for s in ("raw_3c_domestic", "raw_3c_export", "eaeu_cash", "no_credit")}
    with open(DOLYA, encoding="utf-8", newline="") as fh:
        base = list(csv.DictReader(fh))
    rows = []
    for r in base:
        code = r["код_отрасли"].strip()
        imp = float(r["импорт_промеж_тыс_тг"]) * 1000  # тг
        vat = imp * model.RATE_STD
        exp, tot = sh[code]
        s = exp / tot if tot else 0.0
        if code in NON_PAYERS:
            w = {"no_credit": 1.0}
            why = "исключение: зачёта нет, НК ст. 480 п. 1 (зачёт только при использовании в облагаемом обороте); НДС безвозвратно"
        else:
            w = {"eaeu_cash": EAEU_SHARE, "raw_3c_export": (1 - EAEU_SHARE) * s, "raw_3c_domestic": (1 - EAEU_SHARE) * (1 - s)}  # для столбцов веса; расчёт ниже по ядру
            why = "по умолчанию: ввоз ЕАЭС eaeu_cash (ст. 530), третьи страны по доле экспорта (ст. 503 п. 1, 4, ст. 506, ст. 481 п. 2 пп. 1)"
            if code in ("05", "06", "07", "08", "09"):
                why += "; недропользователь вправе вернуть превышение, ст. 125 п. 2 пп. 2) (контракт на недропользование): модель та же"
        un = dict(units)
        if code not in NON_PAYERS:
            # третьи страны одной партией по ядру с долей экспорта s (вес ЕАЭС отдельно); вес_экспорт_3с и вес_внутри_3с в таблице только пояснение
            un["raw_3c_mixed"] = unit_mixed(s)
            w = {"eaeu_cash": EAEU_SHARE, "raw_3c_mixed": 1 - EAEU_SHARE}
        days = sum(w[k] * un[k]["дни"] if un[k]["дни"] is not None else 0 for k in w)
        # заморожено: НДС в год x дни / 365 (закон Литтла), для no_credit заморозки нет (потеря)
        frozen = sum(w[k] * vat * un[k]["дни"] / 365 for k in w if k != "no_credit" and un[k]["дни"] is not None)
        cost = sum(w[k] * vat * un[k]["цена_денег_тг"] / un[k]["НДС_импорта"] for k in w if k != "no_credit")
        loss = sum(w[k] * vat * units[k]["потеря_тг"] / units[k]["НДС_импорта"] for k in w if k == "no_credit")
        rows.append({"код_БНС": code, "группа": GROUP.get(code, "прочие"), "импорт_промеж_тыс_тг": r["импорт_промеж_тыс_тг"],
                     "export_share": round(s, 4), "вес_ЕАЭС": round(w.get("eaeu_cash", 0), 4),
                     "вес_экспорт_3с": round(w.get("raw_3c_export", (1 - EAEU_SHARE) * s if code not in NON_PAYERS else 0), 4), "вес_внутри_3с": round(w.get("raw_3c_domestic", (1 - EAEU_SHARE) * (1 - s) if code not in NON_PAYERS else 0), 4),
                     "вес_без_зачёта": round(w.get("no_credit", 0), 4),
                     "ввозной_НДС_тг": round(vat), "дни_средние": round(days, 1) if code not in NON_PAYERS else "",
                     "заморожено_тг": round(frozen), "цена_денег_тг_в_год": round(cost), "безвозвратно_тг": round(loss), "основание": why})
    live = sorted([x for x in rows if x["заморожено_тг"] > 0], key=lambda x: -x["заморожено_тг"])
    for i, x in enumerate(live, 1):
        x["место_по_заморозке"] = i
    for x in rows:
        x.setdefault("место_по_заморозке", "")
    byd = sorted([x for x in rows if x["дни_средние"] != ""], key=lambda x: -x["дни_средние"])
    for i, x in enumerate(byd, 1):
        x["место_по_дням"] = i
    for x in rows:
        x.setdefault("место_по_дням", "")
    return rows


def main(out=OUT):
    rows = build()
    cols = ["код_БНС", "группа", "импорт_промеж_тыс_тг", "export_share", "вес_ЕАЭС", "вес_экспорт_3с", "вес_внутри_3с", "вес_без_зачёта",
            "ввозной_НДС_тг", "дни_средние", "заморожено_тг", "цена_денег_тг_в_год", "безвозвратно_тг", "место_по_заморозке", "место_по_дням", "основание"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    rr = main()
    print(len(rr), "строк; импорт, млрд", round(sum(float(x["импорт_промеж_тыс_тг"]) for x in rr) / 1e6, 1),
          "; ввозной НДС, млрд", round(sum(x["ввозной_НДС_тг"] for x in rr) / 1e9, 1))
