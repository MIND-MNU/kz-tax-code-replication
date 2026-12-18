"""Покрытие отраслей БНС схемами НДС на ввоз (12.2в, технический пункт).

Берёт 72 отрасли из docs/v4/impvat/sut2023_dolya.csv и помечает те, к которым
в docs/v4/impvat/otrasli.csv привязана схема (связка 08.12.2026, четыре направления;
соответствие по названию, допущение). Схемы новых отраслей здесь НЕ задаются:
это юридическое решение, его принимает владелец или аудитор.
Запуск: python3 tools/pokrytie_otrasley.py > docs/v4/impvat/pokrytie_otrasley.csv
"""
import csv
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "v4", "impvat", "sut2023_dolya.csv")
# Коды БНС, связанные со схемами otrasli.csv (см. reports/v4/ndsimport.md, связка 08.12.2026)
LINKED = {
    "10": "пищевая переработка (ЕАЭС-сырьё, экспорт)",
    "21": "фарма (варианты А и Б, ГОБМП)",
    "23": "стройматериалы, новый завод (365 дн.)",
    "26": "машиностроение (допущение по диапазону 26-30)",
    "27": "машиностроение (допущение по диапазону 26-30)",
    "28": "машиностроение (допущение по диапазону 26-30)",
    "29": "машиностроение (допущение по диапазону 26-30)",
    "30": "машиностроение (допущение по диапазону 26-30)",
}


def main():
    with open(SRC, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["код_БНС", "доля_импорта_в_промеж", "импорт_промеж_к_выпуску",
                  "схема_в_otrasli", "связка_допущение"])
    for r in rows:
        code = r["код_отрасли"]
        link = LINKED.get(code)
        out.writerow([code, r["доля_импорта_в_промеж"], r["импорт_промеж_к_выпуску"],
                      "да" if link else "нет",
                      link or "схема не задана: пробел покрытия, решение владельца или аудитора"])
    print(f"# всего отраслей {len(rows)}, со схемой {len(LINKED)}", file=sys.stderr)


if __name__ == "__main__":
    main()
