"""П-3 (PLAN4.md): пунктуация reports/v3/*.md по отчёту Т-30 (docs/v3/stil_proverka.md), как Т-26.

Правила и защита участков те же, что в tools/punktuatsiya_t26.py (функции берутся оттуда): «;» вне кода,
обратных кавычек и «ёлочек» заменяется на точку (перед заглавной или в конце строки) или запятую, «—» на дефис.
Слова и числа не меняются: проверка последовательности слов и чисел по каждому файлу.
Список правок: docs/v3/punktuaciya_pravki.csv (отчёт, строка, было, стало).

Запуск: python3 tools/punktuatsiya_p3.py [--dry-run]
"""
import csv
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import punktuatsiya_t26 as t26  # noqa: E402

REPORTS_DIR = os.path.join(ROOT, "reports", "v3")
CSV_PATH = os.path.join(ROOT, "docs", "v3", "punktuaciya_pravki.csv")


def changes(before, after):
    """Список (номер строки, было, стало) для изменённых строк."""
    out = []
    for i, (a, b) in enumerate(zip(before.split("\n"), after.split("\n")), 1):
        if a != b:
            out.append((i, a, b))
    return out


def main(argv):
    dry = "--dry-run" in argv
    rows = []
    for path in sorted(glob.glob(os.path.join(REPORTS_DIR, "*.md"))):
        with open(path, encoding="utf-8") as f:
            before = f.read()
        after = t26.fix_text(before)
        ok, why = t26.check_pair(before, after)
        if not ok:
            print(f"ОТКАЗ {os.path.basename(path)}: {why}")
            return 1
        name = os.path.basename(path)
        for i, a, b in changes(before, after):
            rows.append((name, i, a, b))
        if not dry and after != before:
            with open(path, "w", encoding="utf-8") as f:
                f.write(after)
    print("правок строк:", len(rows))
    if not dry:
        with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["отчёт", "строка", "было", "стало"])
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
