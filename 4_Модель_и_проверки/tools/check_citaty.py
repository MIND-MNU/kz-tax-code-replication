"""Дословность цитат в «ёлочках» в reports/v4/*.md и docs/v4/nahodki.md (Т-13 PLAN4.md).

Что делает скрипт:
1) берёт все фрагменты в «ёлочках» из файлов отчётов этапа 12 и из docs/v4/nahodki.md;
2) ищет каждый фрагмент дословно в текстах репозитория sources/ (все .txt, рекурсивно);
   пробелы и переносы сводятся к одному пробелу; фрагмент с многоточием «…» делится на части,
   и каждая часть ищется отдельно;
3) фрагменты, которых нет в sources, перечисляет в отчёте. Это не обязательно ошибка:
   в «ёлочках» бывают и названия находок, термины, слова самого расчёта, цитаты из отчётов
   аудита. Решить, что из этого цитата закона, должен человек (или аудитор).

Тексты отчётов и находок скрипт не меняет. Только sources/ в репозитории (~/RAG/NPA не используется).
Отчёт: docs/v4/citaty_proverka.md.
Запуск: python3 tools/check_citaty.py (этап 12, v4)
        python3 tools/check_citaty.py --set v3 (публикация 1: reports/v3/*.md и docs/v3/nahodki.md, Т-25)

Режим v3 добавляет колонку «вид» (предварительная, по правилу, не ручная разметка):
найденный фрагмент из трёх и более слов = «цитата закона»; из одного-двух слов = «термин или короткое слово»;
не найденный фрагмент, начинающийся с заглавной буквы и не длиннее трёх слов = «название или термин (предположительно)»;
прочие не найденные = «слова отчёта или пояснение (предположительно)». Окончательную разметку делает человек или аудитор.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES_DIR = os.path.join(ROOT, "sources")
REPORT_PATH = os.path.join(ROOT, "docs", "v4", "citaty_proverka.md")
TARGETS = sorted(glob.glob(os.path.join(ROOT, "reports", "v4", "*.md"))) + [
    os.path.join(ROOT, "docs", "v4", "nahodki.md")
]
QUOTE_RE = re.compile(r"«([^»]+)»")
MIN_LEN = 2  # короче двух символов не проверяем


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def _cmp(s):
    """Для сравнения (В4-19 п. 2): «ё» как «е», регистр не учитывается (в законе первая буква строки заглавная, в цитате может быть строчной)."""
    return s.replace("ё", "е").replace("Ё", "Е").lower()


def load_sources(root=ROOT):
    """Словарь {относительный путь файла: нормализованный текст}."""
    texts = {}
    for path in sorted(glob.glob(os.path.join(SOURCES_DIR, "**", "*.txt"), recursive=True)):
        with open(path, encoding="utf8", errors="replace") as f:
            texts[os.path.relpath(path, root)] = _norm(f.read())
    return texts


def find_quotes(path, root=ROOT):
    """Список (номер строки, фрагмент) из одного файла."""
    with open(path, encoding="utf8") as f:
        text = f.read()
    out = []
    for m in QUOTE_RE.finditer(text):  # цитата может переноситься на другую строку
        lineno = text.count("\n", 0, m.start()) + 1
        out.append((lineno, _norm(m.group(1))))
    return out


def check_fragment(fragment, texts):
    """Возвращает (найдено, файл, список частей без совпадения).

    Фрагмент с «…» делится на части; найдено, если каждая часть длиной не меньше MIN_LEN есть
    в каком-то файле. Файл: первый, где нашлась первая часть.
    """
    parts = [p.strip(" ,;:.") for p in re.split(r"…|\.\.\.", fragment)]
    parts = [p for p in parts if len(p) >= MIN_LEN]
    if not parts:
        return False, None, [fragment]
    missing = []
    where = None
    for p in parts:
        pc = _cmp(p)
        hit = next((name for name, t in texts.items() if pc in _cmp(t)), None)
        if hit is None:
            missing.append(p)
        elif where is None:
            where = hit
    return not missing, where, missing


V3_TARGETS = sorted(glob.glob(os.path.join(ROOT, "reports", "v3", "*.md"))) + [
    os.path.join(ROOT, "docs", "v3", "nahodki.md")
]
V3_REPORT_PATH = os.path.join(ROOT, "docs", "v3", "citaty_proverka.md")


def vid_of(fragment, found):
    """Предварительный вид фрагмента (см. докстринг; правило, не ручная разметка)."""
    words = fragment.split()
    if found:
        return "цитата закона" if len(words) >= 3 else "термин или короткое слово"
    if len(words) <= 3 and fragment[:1].isupper():
        return "название или термин (предположительно)"
    return "слова отчёта или пояснение (предположительно)"


def run(targets=None):
    texts = load_sources()
    rows = []
    for target in (TARGETS if targets is None else targets):
        rel = os.path.relpath(target, ROOT)
        for lineno, frag in find_quotes(target):
            ok, where, missing = check_fragment(frag, texts)
            rows.append((rel, lineno, frag, ok, where, missing))
    return rows


def write_report_v3(rows, path=V3_REPORT_PATH):
    total = len(rows)
    found = sum(1 for r in rows if r[3])
    lines = [
        "# Дословность цитат публикации 1 (Т-25)",
        "",
        "Скрипт: tools/check_citaty.py --set v3. Проверены фрагменты в «ёлочках» из reports/v3/*.md и docs/v3/nahodki.md",
        "по текстам sources/ (все .txt в репозитории). Тексты не менялись. Та же проверка, что Т-13 для этапа 12.",
        "",
        f"Всего фрагментов: {total}. Найдено дословно: {found}. Не найдено: {total - found}.",
        "",
        "Колонка «вид» предварительная, по правилу (см. tools/check_citaty.py, vid_of), не ручная разметка.",
        "Не найденное не значит ошибку: это могут быть названия находок, термины и слова отчёта. Цитату закона",
        "с расхождением проверять по тексту из sources вручную (аудитор 2 или 3).",
        "",
        "## Не найдено в sources",
        "",
        "| Файл | Строка | Фрагмент | Не найдено (часть) | Вид |",
        "|---|---|---|---|---|",
    ]
    for rel, lineno, frag, ok, _where, missing in rows:
        if not ok:
            lines.append(f"| {rel} | {lineno} | «{frag}» | {'; '.join(missing)} | {vid_of(frag, False)} |")
    marks = [(rel, ln, frag) for rel, ln, frag, _ok, _w, _m in miss if (rel, frag) in MARKS_AFTER_T21]
    lines += ["", "## Разметка строк, появившихся после Т-21 (В4-19 п. 2)", "",
              "Остальные строки размечены в docs/v4/citaty_razmetka.md (Т-21, снимок docs/v4/citaty_proverka_t21.md).",
              "Цитаты актов вне sources (маслихаты, НК РФ, ОЭСР, B-READY) там же.", "",
              "| Файл | Строка | Фрагмент | Вид | Пояснение |", "|---|---|---|---|---|"]
    for rel, ln, frag in marks:
        v, why = MARKS_AFTER_T21[(rel, frag)]
        lines.append(f"| {rel} | {ln} | «{frag}» | {v} | {why} |")
    lines += ["", "## Найдено дословно", "", "| Файл | Строка | Фрагмент | Где в sources | Вид |", "|---|---|---|---|---|"]
    for rel, lineno, frag, ok, where, _missing in rows:
        if ok:
            lines.append(f"| {rel} | {lineno} | «{frag}» | {where} | {vid_of(frag, True)} |")
    with open(path, "w", encoding="utf8") as f:
        f.write("\n".join(lines) + "\n")
    return total, found, total - found


# В4-19 п. 2: разметка строк, появившихся после Т-21 (Т-21 размечал снимок из 135 строк, docs/v4/citaty_proverka_t21.md).
# Вид: Ц цитата закона, Т название или термин, С слова отчёта. (файл, фрагмент) -> (вид, пояснение)
MARKS_AFTER_T21 = {
    ("reports/v4/avtoperevozchik.md", "почти 1,5 трлн тенге"): ("С", "число из прессы (Bizmedia), не закон; помечено «НЕ СВЕРЕНО»"),
    ("reports/v4/marketplace.md", "завышал"): ("С", "слово отчёта о знаке ошибки; после Г4-43 текст исправлен: прежний расчёт занижал остаток"),
    ("reports/v4/medicina.md", "половина выручки ОСМС"): ("С", "слова запроса или отчёта, не закон"),
    ("reports/v4/medicina.md", "половина выручки платная"): ("С", "слова запроса или отчёта, не закон"),
    ("reports/v4/ndsimport.md", "Связка долей со схемами otrasli.csv"): ("Т", "название раздела"),
    ("reports/v4/ndsimport.md", "Схемы по норме для всех 72 кодов"): ("Т", "название пункта плана"),
    ("reports/v4/ndsimport.md", "стройматериалы"): ("Т", "название отрасли"),
    ("reports/v4/ndsimport.md", "Объём первой волны"): ("Т", "заголовок CLAUDE.md, не закон"),
    ("reports/v4/ndsimport.md", "Технические пункты на Haiku"): ("Т", "название решения владельца, не закон"),
    ("reports/v4/vozvrat_otrasli.md", "2."): ("С", "номер пункта, не цитата"),
    ("reports/v4/vozvrat_otrasli.md", "Export of goods and services"): ("Т", "название строки таблицы ресурсов и использования БНС"),
    ("reports/v4/vozvrat_otrasli.md", "General demand for goods and services"): ("Т", "название строки таблицы ресурсов и использования БНС"),
    ("reports/v4/vozvrat_otrasli.md", "Использование"): ("Т", "название раздела таблицы"),
}


def write_report(rows, path=REPORT_PATH):
    total = len(rows)
    found = sum(1 for r in rows if r[3])
    miss = [r for r in rows if not r[3]]
    lines = [
        "# Дословность цитат этапа 12 (Т-13)",
        "",
        "Скрипт: tools/check_citaty.py. Проверены фрагменты в «ёлочках» из reports/v4/*.md и docs/v4/nahodki.md",
        "по текстам sources/ (все .txt в репозитории). Тексты не менялись.",
        "",
        f"Всего фрагментов: {total}. Найдено дословно: {found}. Не найдено: {len(miss)}.",
        "",
        "Не найденное не значит ошибку: это могут быть названия находок, термины расчёта и слова отчёта,",
        "а не цитаты закона. Проверить вручную: цитата из закона или нет; если из закона, сверить с текстом.",
        "",
        "## Не найдено в sources",
        "",
        "| Файл | Строка | Фрагмент | Не найдено (часть) |",
        "|---|---|---|---|",
    ]
    for rel, lineno, frag, _ok, _where, missing in miss:
        lines.append(f"| {rel} | {lineno} | «{frag}» | {'; '.join(missing)} |")
    lines += ["", "## Найдено дословно", "", "| Файл | Строка | Фрагмент | Где в sources |", "|---|---|---|---|"]
    for rel, lineno, frag, ok, where, _missing in rows:
        if ok:
            lines.append(f"| {rel} | {lineno} | «{frag}» | {where} |")
    with open(path, "w", encoding="utf8") as f:
        f.write("\n".join(lines) + "\n")
    return total, found, len(miss)


if __name__ == "__main__":
    if "--set" in sys.argv and sys.argv[sys.argv.index("--set") + 1] == "v3":
        total, found, missed = write_report_v3(run(V3_TARGETS))
        print(f"фрагментов {total}, дословно найдено {found}, не найдено {missed}; отчёт {V3_REPORT_PATH}")
    else:
        total, found, missed = write_report(run())
        print(f"фрагментов {total}, дословно найдено {found}, не найдено {missed}; отчёт {REPORT_PATH}")
