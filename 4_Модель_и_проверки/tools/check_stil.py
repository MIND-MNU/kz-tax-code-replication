"""Проверка стиля отчётов этапа 12 (Т-15 PLAN4.md): только поиск, текст отчётов не меняется.

Что ищет в reports/v4/*.md (кодовые блоки ``` и строки внутри `обратных кавычек` не учитываются):
1) длинное тире «—» (CLAUDE.md: ставить двоеточие, запятую или дефис);
2) точка с запятая «;» в тексте;
3) английские кавычки " (нужны «ёлочки»);
4) канцелярские обороты из списка BUREAU (список составлен исполнителем 6, готового списка в docs/v3 нет).

Отчёт: docs/v4/stil_proverka.md (счётчики по файлам и номера строк).
Запуск: python3 tools/check_stil.py
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(ROOT, "reports", "v4")
REPORT_PATH = os.path.join(ROOT, "docs", "v4", "stil_proverka.md")

DASH = "—"
CATEGORIES = ("длинное тире", "точка с запятой", "английские кавычки", "канцелярский оборот")
BUREAU = (
    "следует отметить",
    "необходимо отметить",
    "важно отметить",
    "стоит отметить",
    "следует подчеркнуть",
    "таким образом",
    "в рамках данного",
    "в данном случае",
    "вышеизложенн",
    "нижеизложенн",
    "представляет собой",
    "является таковым",
)
CODE_SPAN_RE = re.compile(r"`[^`]*`")
MAX_FRAGMENT = 140


def _plain(line):
    """Строка без участков в обратных кавычках (код и идентификаторы)."""
    return CODE_SPAN_RE.sub("", line)


def scan_text(text):
    """Список (номер строки, категория, фрагмент) по тексту одного отчёта."""
    found = []
    in_fence = False
    for no, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        plain = _plain(line)
        frag = line.strip()[:MAX_FRAGMENT]
        if DASH in plain:
            found.append((no, "длинное тире", frag))
        if ";" in plain:
            found.append((no, "точка с запятой", frag))
        if '"' in plain:
            found.append((no, "английские кавычки", frag))
        norm = plain.lower().replace("ё", "е")
        for phrase in BUREAU:
            if phrase in norm:
                found.append((no, "канцелярский оборот", f"«{phrase}»: {frag}"))
    return found


def scan_reports(reports_dir=REPORTS_DIR):
    """{имя файла: список находок} по всем reports/v4/*.md (без рекурсии)."""
    result = {}
    for path in sorted(glob.glob(os.path.join(reports_dir, "*.md"))):
        with open(path, encoding="utf8") as f:
            result[os.path.basename(path)] = scan_text(f.read())
    return result


def build_report(results, title="# Проверка стиля отчётов этапа 12 (Т-15)"):
    total = {c: 0 for c in CATEGORIES}
    lines = [
        title,
        "",
        "Скрипт `tools/check_stil.py` только находит проблемы. Текст отчётов не правился, решения по строкам не принимались.",
        "Кодовые блоки и участки в обратных кавычках не учитываются. Канцелярские обороты: список в скрипте, его составил исполнитель 6.",
        "",
        "## Итог по файлам",
        "",
        "| Файл | " + " | ".join(CATEGORIES) + " | Всего |",
        "|---|" + "---:|" * (len(CATEGORIES) + 1),
    ]
    for name, found in results.items():
        counts = {c: 0 for c in CATEGORIES}
        for _, cat, _ in found:
            counts[cat] += 1
            total[cat] += 1
        row = " | ".join(str(counts[c]) for c in CATEGORIES)
        lines.append(f"| {name} | {row} | {len(found)} |")
    lines.append(
        "| **Всего** | " + " | ".join(str(total[c]) for c in CATEGORIES)
        + f" | **{sum(total.values())}** |"
    )
    lines += ["", "## Находки по строкам", ""]
    for name, found in results.items():
        if not found:
            continue
        lines.append(f"### {name}")
        lines.append("")
        for no, cat, frag in found:
            lines.append(f"- стр. {no}, {cat}: `{frag}`")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


V3_REPORTS_DIR = os.path.join(ROOT, "reports", "v3")
V3_REPORT_PATH = os.path.join(ROOT, "docs", "v3", "stil_proverka.md")


def run_v3():
    """Т-30: та же проверка для публикации 1 (reports/v3), текст не меняется."""
    results = scan_reports(V3_REPORTS_DIR)
    report = build_report(results, title="# Проверка стиля отчётов публикации 1 (Т-30)")
    os.makedirs(os.path.dirname(V3_REPORT_PATH), exist_ok=True)
    with open(V3_REPORT_PATH, "w", encoding="utf8") as f:
        f.write(report)
    return results, V3_REPORT_PATH


def main(argv=None):
    import sys

    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["v3"]:
        results, path = run_v3()
    else:
        results = scan_reports()
        report = build_report(results)
        os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
        with open(REPORT_PATH, "w", encoding="utf8") as f:
            f.write(report)
        path = REPORT_PATH
    n = sum(len(v) for v in results.values())
    print(f"файлов: {len(results)}, находок: {n}. Отчёт: {path}")


if __name__ == "__main__":
    main()
