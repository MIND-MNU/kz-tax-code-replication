"""Т-26 (PLAN4.md): пунктуация reports/v4/*.md по отчёту Т-15 (docs/v4/stil_proverka.md).

Что меняется:
1) длинное тире «—» (CLAUDE.md: ставить двоеточие, запятую или дефис): по отчёту Т-15 его 0, на всякий случай
   заменяется на дефис (длина строки не меняется), если вдруг появится;
2) точка с запятая «;» вне кода, обратных кавычек и текста в «ёлочках» (там это дословная цитата нормы):
   перед заглавной буквой или в конце строки ставится точка, в остальных случаях запятая. Пробелы вокруг не меняются.

Что не меняется: слова, числа, цитаты в «ёлочках», блоки кода, обратные кавычки, en-dash в диапазонах («2025 – 2027»).
Проверка: последовательность слов и чисел (\\w+) до и после совпадает, длины строк совпадают, отличаются только
символы, которые были «;» или «—».

Запуск: python3 tools/punktuatsiya_t26.py            (правит файлы и пишет docs/v4/punktuatsiya_t26.md)
        python3 tools/punktuatsiya_t26.py --dry-run  (только считает, ничего не пишет)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(ROOT, "reports", "v4")
REPORT_PATH = os.path.join(ROOT, "docs", "v4", "punktuatsiya_t26.md")

WORD_RE = re.compile(r"\w+")


def _next_nonspace(line, pos):
    m = re.search(r"\S", line[pos:])
    return m.group(0) if m else None


def _fix_line(line, stats):
    """Меняет «;» и «—» вне защищённых участков в одной строке. Защищено: `код`, «цитата»."""
    out = []
    in_backtick = False
    guill = 0
    for i, ch in enumerate(line):
        if ch == "`":
            in_backtick = not in_backtick
            out.append(ch)
            continue
        if in_backtick:
            out.append(ch)
            continue
        if ch == "«":
            guill += 1
            out.append(ch)
            continue
        if ch == "»":
            guill = max(0, guill - 1)
            out.append(ch)
            continue
        if guill > 0:
            out.append(ch)
            continue
        if ch == ";":
            nxt = _next_nonspace(line, i + 1)
            if nxt is None or nxt.isupper():
                out.append(".")
                stats["semicolon_dot"] += 1
            else:
                out.append(",")
                stats["semicolon_comma"] += 1
            continue
        if ch == "—":
            out.append("-")
            stats["dash"] += 1
            continue
        out.append(ch)
    return "".join(out)


def fix_text(text, stats=None):
    """Возвращает исправленный текст. Блоки ``` не трогаются."""
    if stats is None:
        stats = {"semicolon_dot": 0, "semicolon_comma": 0, "dash": 0}
    lines = text.split("\n")
    result = []
    in_fence = False
    for line in lines:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            result.append(line)
            continue
        if in_fence:
            result.append(line)
            continue
        result.append(_fix_line(line, stats))
    return "\n".join(result)


def check_pair(before, after):
    """Проверка: слова и числа совпадают, длины совпадают, отличия только в «;» и «—»."""
    if WORD_RE.findall(before) != WORD_RE.findall(after):
        return False, "последовательность слов или чисел изменилась"
    if len(before) != len(after):
        return False, "длина текста изменилась"
    for a, b in zip(before, after):
        if a != b and a not in ";—":
            return False, "изменён символ, который не был «;» или «—»"
    return True, "ok"


def leftover(text):
    """Сколько «;» и «—» осталось вне кода, обратных кавычек и «ёлочек»."""
    stats = {"semicolon_dot": 0, "semicolon_comma": 0, "dash": 0}
    lines = text.split("\n")
    count = 0
    in_fence = False
    for line in lines:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        fixed = _fix_line(line, stats)
        count += sum(1 for a, b in zip(line, fixed) if a != b)
    return count


def main(argv):
    dry = "--dry-run" in argv
    rows = []
    total = {"semicolon_dot": 0, "semicolon_comma": 0, "dash": 0}
    ok_all = True
    for path in sorted(glob.glob(os.path.join(REPORTS_DIR, "*.md"))):
        with open(path, encoding="utf-8") as f:
            before = f.read()
        stats = {"semicolon_dot": 0, "semicolon_comma": 0, "dash": 0}
        after = fix_text(before, stats)
        ok, why = check_pair(before, after)
        if not ok:
            ok_all = False
            print(f"ОТКАЗ {os.path.basename(path)}: {why}")
            continue
        for k in total:
            total[k] += stats[k]
        name = os.path.basename(path)
        rows.append((name, stats["semicolon_dot"], stats["semicolon_comma"], stats["dash"]))
        if not dry and after != before:
            with open(path, "w", encoding="utf-8") as f:
                f.write(after)
    if not ok_all:
        return 1
    if dry:
        for r in rows:
            print(r)
        print("итого:", total)
        return 0
    lines = [
        "# Пунктуация reports/v4/*.md (Т-26)",
        "",
        "Скрипт `tools/punktuatsiya_t26.py` (исполнитель 3, 08.12.2026). Заменены только «;» и «—» вне кода, обратных",
        "кавычек и «ёлочек». Слова, числа и цитаты не менялись: проверка последовательности слов и чисел по каждому файлу",
        "пройдена. En-dash в диапазонах («2025 – 2027») не трогался.",
        "",
        "| Файл | «;» на точку | «;» на запятую | «—» |",
        "|---|---:|---:|---:|",
    ]
    for name, d, c, dash in rows:
        lines.append(f"| {name} | {d} | {c} | {dash} |")
    lines.append(f"| **Всего** | {total['semicolon_dot']} | {total['semicolon_comma']} | {total['dash']} |")
    lines.append("")
    lines.append(f"Осталось «;» вне защищённых участков: {sum(leftover(open(p, encoding='utf-8').read()) for p in glob.glob(os.path.join(REPORTS_DIR, '*.md')))}.")
    lines.append("")
    lines.append("Статус: ждёт аудита.")
    lines.append("")
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("итого:", total, "файлов:", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
