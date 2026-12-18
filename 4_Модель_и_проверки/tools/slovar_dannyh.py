"""Словарь данных публикации 2: инвентаризация CSV в docs/v4/.

Для каждого CSV выводит путь, число строк, колонки и единицы, которые можно
понять по названию колонки. Где в тексте проекта упоминается файл, пишет путь
к этому месту. Смысл колонок и источник чисел в файле не угадываются:
если их нет в самом файле, ставится пометка «см. отчёт» или «не указано».
Запуск: python3 tools/slovar_dannyh.py > docs/v4/slovar_dannyh.md
"""
import csv
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEARCH_DIRS = ["reports", "docs"]
UNIT_HINTS = [
    (r"%|доля|ставк", "проценты или доли (уточнить по строке)"),
    (r"тг|тенге|денеж|\bден\b", "тенге"),
    (r"млн|млрд", "млн/млрд (уточнить по заголовку)"),
    (r"дн", "дни"),
    (r"\bт\b|тонн", "тонны"),
    (r"год", "год"),
]


def read_csv(path):
    for enc in ("utf-8-sig", "cp1251"):
        try:
            with open(path, encoding=enc, newline="") as fh:
                rows = list(csv.reader(fh))
            return rows, enc
        except UnicodeDecodeError:
            continue
    return [], "не читается"


def units_for(col):
    low = col.lower()
    found = [label for pat, label in UNIT_HINTS if re.search(pat, low)]
    return "; ".join(found) if found else "не указано в колонке"


def mentions(name):
    hits = []
    for d in SEARCH_DIRS:
        for p in glob.glob(os.path.join(ROOT, d, "**", "*.md"), recursive=True):
            if p.endswith("slovar_dannyh.md"):
                continue
            try:
                with open(p, encoding="utf-8") as fh:
                    if name in fh.read():
                        hits.append(os.path.relpath(p, ROOT))
            except (UnicodeDecodeError, OSError):
                pass
    return hits[:4]


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "docs", "v4", "**", "*.csv"), recursive=True))
    print("# Словарь данных публикации 2 (docs/v4/*.csv)\n")
    print("Сгенерировано tools/slovar_dannyh.py. Колонки и строки взяты из самих файлов.")
    print("«Единицы» угаданы по названию колонки, проверить по отчёту.")
    print("«Упоминается в» показывает, где в отчётах и docs/ файл назван; источник числа ищи там.")
    print("Источник и смысл колонок в файле не указаны, если в таблице ниже стоит «не указано».")
    print("Пункт Т-8 (исполнитель 8), ждёт аудита.\n")
    print(f"Всего файлов: {len(files)}\n")
    for f in files:
        rel = os.path.relpath(f, ROOT)
        rows, enc = read_csv(f)
        header = rows[0] if rows else []
        n = max(len(rows) - 1, 0)
        print(f"## {rel}\n")
        print(f"- строк данных: {n}; кодировка: {enc}")
        ref = mentions(os.path.basename(f))
        print(f"- упоминается в: {', '.join(ref) if ref else 'не найдено в reports/ и docs/'}")
        if not header:
            print("- колонки: нет заголовка или файл пуст\n")
            continue
        print("\n| колонка | единицы (по названию) |\n|---|---|")
        for col in header:
            print(f"| {col.replace('|', '/')} | {units_for(col)} |")
        print()


if __name__ == "__main__":
    main()
