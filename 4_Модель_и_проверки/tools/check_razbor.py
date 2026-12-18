"""Механическая проверка разбора docs/v3/opredelennost_model_razbor.csv (11.40м-хвост, Т-4 PLAN4.md).

Проверяет только то, что можно проверить без чтения смысла:
1) статья существует в тексте источника (НК: sources/nk, СК: sources/social, ОСМС: sources/osms);
2) пункт (п. N) существует в статье (строка, начинающаяся с «N. »), подпункты (пп. k)) тоже;
3) каждая цитата в «ёлочках» из колонки «суть пометки» входит в текст статьи дословно
   (пробелы и переносы строк сводятся к одному пробелу; многоточие «…» делит цитату на части).

Решения в CSV скрипт не меняет. Отчёт: docs/v3/razbor_mehproverka.md.
Запуск: python3 tools/check_razbor.py
"""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "docs", "v3", "opredelennost_model_razbor.csv")
REPORT_PATH = os.path.join(ROOT, "docs", "v3", "razbor_mehproverka.md")
SOURCE_DIRS = {"nk": "sources/nk", "sk": "sources/social", "osms": "sources/osms"}
# Числа до правки Т-22 (версия скрипта из Т-4, отчёт от 08.12.2026): для таблицы «до и после» в отчёте.
BEFORE = {"total": 1937, "no_article": 0, "unchecked": 1, "format_label": 110, "point": 129,
          "quotes": 236, "one_unnumbered": 0}
HEAD_RE = re.compile(r"^Статья\s+(\d+(?:-\d+)?)\.")
QUOTE_RE = re.compile(r"«([^»]+)»")


CYR = "А-Яа-яЁё"
# «п. N» и «п. N)» (в последнем случае подпункт записан как пункт); «подп.» и «пп.» сюда не попадают.
POINT_RE = re.compile(rf"(?<![{CYR}])п\.\s*(\d+(?:-\d+)?)(\)?)")
# «пп. k)» и «подп. k)»: номера подпунктов в одном списке, например «пп. 1), 3)» или «пп. 4.1), 4.5)».
SUBS_START_RE = re.compile(rf"(?<![{CYR}])(?:пп|подп)\.\s*")
SUB_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)\)")
# Конец списка подпунктов: следующая ссылка, часть, абзац, таблица или скобка.
SUBS_STOP_RE = re.compile(rf"\s(?:п|ст|ч|абз\w*|таблиц\w*|часть|абзац\w*)\b|[(;]")
# Ссылки на таблицы и позиции: номер в них не номер пункта статьи, скрипт их не проверяет.
NO_CHECK_RE = re.compile(r"таблиц|позици|строк")


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def _key(s):
    """Сравнение цитат: регистр, ё и е, все виды тире и кавычки не различаются."""
    s = _norm(s).lower().replace("ё", "е")
    s = re.sub(r"[‐‑‒–—−]", "-", s)
    return re.sub(r"[«»“”\"]", "", s)


def build_index(root=ROOT):
    """Словарь {акт: {номер статьи: текст}}; несколько файлов одной статьи склеиваются."""
    index = {}
    for act, rel in SOURCE_DIRS.items():
        d = os.path.join(root, rel)
        arts = {}
        for name in sorted(os.listdir(d)):
            if not name.endswith(".txt"):
                continue
            with open(os.path.join(d, name), encoding="utf8") as f:
                text = f.read()
            m = HEAD_RE.search(text.lstrip()[:300])
            if not m:
                continue
            arts[m.group(1)] = arts.get(m.group(1), "") + "\n" + text
        index[act] = arts
    return index


def article_text(index, act, article):
    return index.get(act, {}).get(article)


def article_has_numbered_points(text):
    return re.search(r"(?m)^\s*\d+(?:-\d+)?\. ", text) is not None


def check_point(text, point, subs):
    """Список проблем с пунктом и подпунктами внутри текста статьи (пометки см. check_point_ex)."""
    return check_point_ex(text, point, subs)[0]


def check_point_ex(text, point, subs):
    """Возвращает (проблемы, пометка) для пункта и подпунктов внутри текста статьи.

    Пункт 1 без номера: если в статье нет ни одного пронумерованного пункта (первый абзац
    статьи идёт подпунктами без «1.»), это не ошибка ссылки, а особенность источника: пометка.
    """
    problems = []
    note = ""
    point = None if point is None else str(point)
    subs = [str(k) for k in subs]
    if point is not None and not re.search(rf"(?m)^\s*{re.escape(point)}\. ", text):
        if not article_has_numbered_points(text) and re.search(rf"(?m)^\s*{re.escape(point)}\) ", text):
            # статья без нумерованных пунктов: в источнике пункт записан подпунктом с тем же номером
            note = f"пункт {point} в источнике записан подпунктом {point}) (статья без нумерованных пунктов)"
        elif point == "1" and not article_has_numbered_points(text):
            note = "пункт 1 не пронумерован в источнике (статья без нумерованных пунктов)"
        else:
            problems.append(f"нет пункта {point}")
    for k in subs:
        if not re.search(rf"(?m)^\s*{re.escape(k)}\) ", text):
            problems.append(f"нет подпункта {k})")
    return problems, note


def parse_point(punkt):
    """'п. 2 пп. 1), 3)' -> ('2', ['1', '3']). 'пп. 6)' -> (None, ['6']). 'п. 1-1' -> ('1-1', []).
    'подп. 2)' и 'пп.' не принимаются за пункт. Текст в скобках (ссылки на другие редакции) не разбирается.
    Метки без «п. N» (абзац, часть, таблица, ст. N) -> (None, []) и отдельный статус."""
    s = re.sub(r"\([^()]*\)", "", punkt)
    m = POINT_RE.search(s)
    point, subs = None, []
    if m:
        if m.group(2):  # «п. 5)» — подпункт, записанный как пункт
            subs.append(m.group(1))
        else:
            point = m.group(1)
    m2 = SUBS_START_RE.search(s)
    if m2:
        seg = s[m2.end():]
        stop = SUBS_STOP_RE.search(seg)
        if stop:
            seg = seg[:stop.start()]
        subs += SUB_NUM_RE.findall(seg)
    return point, subs


def is_format_label(punkt):
    """Ссылка не проверяется по номерам: таблица, абзац без номера пункта, часть, ст. N, наименование.

    «п. 2 (абзац второй)» проверяется как пункт 2: абзац внутри пункта существует, если существует пункт.
    «п. 22 таблицы» не проверяется: 22 здесь номер строки таблицы, а не пункта статьи."""
    if NO_CHECK_RE.search(punkt):
        return True
    s = re.sub(r"\([^()]*\)", "", punkt)
    has_point = POINT_RE.search(s) is not None
    has_subs = re.search(rf"(?<![{CYR}])(?:пп|подп)\.\s*\d", s) is not None
    return not (has_point or has_subs)


def quote_missing(quote, text_norm):
    """Список частей цитаты, которых нет в тексте статьи (многоточие делит цитату)."""
    missing = []
    for part in quote.split("…"):
        part = _key(part).strip(" .,;:")
        if len(part) < 4:
            continue
        if part not in text_norm:
            missing.append(part)
    return missing


def run(index=None, rows=None):
    if index is None:
        index = build_index()
    if rows is None:
        with open(CSV_PATH, encoding="utf8") as f:
            rows = list(csv.DictReader(f))
    results = []
    for i, r in enumerate(rows, start=2):  # строка 1 — заголовок
        act = r["акт"].strip()
        art = r["статья"].strip()
        problems = []
        if not re.fullmatch(r"\d+(?:-\d+)?", art):
            problems.append(f"статья записана составно «{art}», скриптом не проверена")
            results.append((i, act, art, r["пункт"], problems, [], ""))
            continue
        text = article_text(index, act, art)
        if text is None:
            problems.append(f"статья {art} не найдена в sources ({act})")
            results.append((i, act, art, r["пункт"], problems, [], ""))
            continue
        point, subs = parse_point(r["пункт"])
        text_norm = _key(text)
        bad_quotes = []
        for q in QUOTE_RE.findall(r["суть пометки"]):
            miss = quote_missing(q, text_norm)
            if miss:
                bad_quotes.append((q, miss))
        if is_format_label(r["пункт"]):
            results.append((i, act, art, r["пункт"], [], bad_quotes, "формат ссылки не проверяется скриптом"))
            continue
        pt_problems, note = check_point_ex(text, point, subs)
        results.append((i, act, art, r["пункт"], problems + pt_problems, bad_quotes, note))
    return results


def write_report(results, path=REPORT_PATH):
    total = len(results)
    unres = [x for x in results if x[6] == "" and x[4] and "составно" in x[4][0]]
    fmt = [x for x in results if x[6].startswith("формат")]
    one_unnum = [x for x in results if x[6].startswith("пункт ")]
    no_art = [x for x in results if x[4] and "не найдена" in x[4][0]]
    pt = [x for x in results if x[4] and not any("не найдена" in p or "составно" in p for p in x[4])]
    quotes = [x for x in results if x[5]]
    now = {"total": total, "no_article": len(no_art), "unchecked": len(unres), "format_label": len(fmt),
           "point": len(pt), "quotes": len(quotes), "one_unnumbered": len(one_unnum)}
    lines = [
        "# Механическая проверка разбора 11.40м-хвост (Т-4, PLAN4.md)",
        "",
        "Проверяет скрипт `tools/check_razbor.py` по `docs/v3/opredelennost_model_razbor.csv`: статья есть в sources,",
        "пункт и подпункты есть в статье, цитаты в «ёлочках» из колонки «суть пометки» входят в текст статьи дословно.",
        "Решения в CSV не менялись. Смысл строк скриптом не оценивался: несовпадение цитаты означает, что её надо",
        "сверить вручную (возможна перефразировка, а не ошибка). Результат ждёт аудита.",
        "",
        "## Итог",
        "",
        f"- строк в CSV: {total}",
        f"- статья не найдена в sources: {len(no_art)}",
        f"- составная запись статьи (не проверена скриптом): {len(unres)}",
        f"- абзац, таблица, часть или наименование вместо пункта: {len(fmt)}, не проверяются скриптом",
        f"- статья без нумерованных пунктов: пункт в ссылке есть как подпункт или первый абзац без номера: {len(one_unnum)}, пометка, не ошибка ссылки",
        f"- пункт или подпункт не найден в тексте статьи: {len(pt)}",
        f"- строк с цитатой, которой нет в тексте статьи дословно: {len(quotes)}",
        "",
        "## Числа до и после правки скрипта (Т-22, 08.12.2026)",
        "",
        "| показатель | до | после |",
        "|---|---|---|",
        f"| строк в CSV | {BEFORE['total']} | {now['total']} |",
        f"| статья не найдена в sources | {BEFORE['no_article']} | {now['no_article']} |",
        f"| составная запись статьи | {BEFORE['unchecked']} | {now['unchecked']} |",
        f"| абзац, таблица, часть вместо пункта (не проверяется) | {BEFORE['format_label']} | {now['format_label']} |",
        f"| статья без нумерованных пунктов (пометка, не ошибка) | 0 | {now['one_unnumbered']} |",
        f"| пункт или подпункт не найден | {BEFORE['point']} | {now['point']} |",
        f"| строк с цитатой вне текста статьи | {BEFORE['quotes']} | {now['quotes']} |",
        "",
        "Что изменено в скрипте: «подп.» и «пп.» больше не читаются как «п.»; подпункты с точкой (4.1) и пункты",
        "с дефисом (1-1) разбираются; «п. N)» проверяется как подпункт; текст в скобках (ссылки на другие редакции)",
        "не разбирается; таблицы и позиции не проверяются по номерам; абзац без номера пункта не проверяется, абзац",
        "внутри пункта проверяется по пункту; статья без нумерованных пунктов: пункт в ссылке ищется как подпункт.",
        "Цитаты сравниваются без учёта регистра, ё и е и видов тире и кавычек. Решения в CSV не менялись.",
        "Осталось: 12 расхождений по пунктам и подпунктам (нет в тексте статьи, в том числе оформление ссылки",
        "«подп. 1), 2)) п. 1 ст. 383» в строке статьи 842), 228 цитат не найдены дословно: их разбор, как в Т-21.",
        "",
        "## Пункт или статья не найдены",
        "",
        "| строка CSV | акт | статья | пункт | проблема |",
        "|---|---|---|---|---|",
    ]
    for i, act, art, punkt, probs, _, _n in results:
        if probs:
            lines.append(f"| {i} | {act} | {art} | {punkt} | {'; '.join(probs)} |")
    lines += ["", "## Цитаты, которых нет в тексте статьи дословно", "", "| строка CSV | акт | статья | пункт | цитата | не найдено |", "|---|---|---|---|---|---|"]
    for i, act, art, punkt, _, bad, _n in results:
        for q, miss in bad:
            lines.append(f"| {i} | {act} | {art} | {punkt} | «{q[:160]}» | {'; '.join(m[:80] for m in miss)[:200]} |")
    with open(path, "w", encoding="utf8") as f:
        f.write("\n".join(lines) + "\n")
    return now


if __name__ == "__main__":
    res = run()
    summary = write_report(res)
    print(summary)
    sys.exit(0)
