"""Проверка полноты по реестру открытых вопросов (М-2).

Статья НК не считается закрытой, пока у неё есть строка docs/v4/otkrytye_voprosy.csv со статусом «открыт»
(вопрос без решения). Закрытой по сверке рус/каз считается статья из docs/v4/rus_kaz_polnaya_progress.csv.
Запуск: python3 tools/polnota_check.py   (пишет docs/v4/polnota_otkrytye.csv: статья, открытых вопросов, сверка рус/каз)
"""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "docs" / "v4" / "otkrytye_voprosy.csv"
PROG = ROOT / "docs" / "v4" / "rus_kaz_polnaya_progress.csv"
OUT = ROOT / "docs" / "v4" / "polnota_otkrytye.csv"


def open_by_article() -> Counter:
    c: Counter = Counter()
    with open(REG, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["статус"] == "открыт" and r["акт"] == "НК" and r["статья"]:
                c[r["статья"]] += 1
    return c


def sverennye() -> set[str]:
    with open(PROG, encoding="utf-8", newline="") as f:
        return {r["статья"] for r in csv.DictReader(f)}


def is_closed(article: str) -> bool:
    """Статья закрыта: сверена рус/каз и нет открытого вопроса без решения."""
    return str(article) in sverennye() and open_by_article()[str(article)] == 0


def main() -> None:
    op, sv = open_by_article(), sverennye()
    arts = sorted(set(op) | sv, key=lambda a: (int(a.split("-")[0]), a))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["статья", "открытых вопросов", "сверена рус/каз", "закрыта"])
        for a in arts:
            w.writerow([a, op[a], "да" if a in sv else "нет", "да" if is_closed(a) else "нет"])
    blocked = [a for a in sv if op[a]]
    print(f"статей в сверке {len(sv)}, с открытым вопросом {len(blocked)}, не закрыты из-за вопросов: {sorted(blocked, key=lambda a:int(a.split('-')[0]))}")


if __name__ == "__main__":
    main()
