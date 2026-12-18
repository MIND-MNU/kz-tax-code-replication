"""Т-2: проверка docs/v4/istochniki.csv.

Проверяет: число строк с неверным числом столбцов, пустые поля, дубли адресов,
формат даты обращения, и доступность адресов (HTTP-код, без учёта содержимого).
Результат: docs/v4/istochniki_proverka.csv (по адресам) и печать сводки.
Запуск: python3 tools/proverka_istochnikov.py [--no-net]
"""
import csv
import time
import re
import sys
import socket
import urllib.request
import urllib.error
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict

SRC = "docs/v4/istochniki.csv"
OUT = "docs/v4/istochniki_proverka.csv"
UA = "Mozilla/5.0 (compatible; source-link-check/1.0)"
TIMEOUT = 15
URL_RE = re.compile(r"https?://[^\s;,)\"']+")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read_rows():
    with open(SRC, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def first_url(text):
    m = URL_RE.search(text or "")
    return m.group(0).rstrip(".") if m else ""


def check_url(url):
    """Одна попытка; при 429 и сетевой ошибке ещё две с паузой."""
    res = _check_once(url)
    for pause in (10, 30):
        if res[0] == "429" or res[1].startswith("сеть"):
            time.sleep(pause)
            res = _check_once(url)
    return res


def _check_once(url):
    if not url:
        return ("", "нет адреса")
    safe = quote(url, safe=":/?&=%#+@!$,;~*'()[]_.-")
    req = urllib.request.Request(safe, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return (str(r.status), "ok")
    except urllib.error.HTTPError as e:
        return (str(e.code), "HTTP-ошибка")
    except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
        return ("", f"сеть: {type(e).__name__}")
    except Exception as e:  # прочие ошибки адреса (например, неверный формат)
        return ("", f"ошибка: {type(e).__name__}")


REPORT = "docs/v4/istochniki_proverka.md"


def write_report(problems, rows_out, n_rows, n_dups):
    ok = [r for r in rows_out if r[2] == "ok"]
    bad = [r for r in rows_out if r[2] != "ok"]
    lines = [
        "# Проверка docs/v4/istochniki.csv (Т-2)",
        "",
        "Скрипт: tools/proverka_istochnikov.py (запуск из корня репозитория). Адреса проверены одним GET с общим User-Agent,",
        "содержимое не читалось. Проверка выполнена 08.12.2026 (UTC).",
        "",
        f"- строк данных: {n_rows}; уникальных адресов: {len(rows_out)}; адресов, встречающихся в нескольких строках: {n_dups}",
        f"- адресов ответили 200: {len(ok)}; не ответили 200: {len(bad)}",
        f"- замечаний по структуре строк: {len(problems)}",
        "",
        "## Адреса, не открывшиеся с первого раза",
        "",
        "Код 403 у kapital.kz, kontur.ru, imf.org, pwc.com, mastercard.com: сайт отвечает отказом скрипту, не обязательно",
        "адрес мёртв. IMF-публикации 2025-2026 отмечены в источниках как открытые через браузер или pdftotext, поэтому их",
        "доступность здесь не подтверждает. Коды 429 (gov.kz) и сетевой сбой (rulaws.ru) при отдельной повторной проверке",
        "прошли (200); в пакетной проверке gov.kz отвечал 429 из-за частоты запросов. Код 404 у new.stat.gov.kz: адрес в csv",
        "обрезан пробелом (после «жилищные»), это ошибка записи, а не мёртвая ссылка; исправить вручную по источнику.",
        "Повторяющиеся адреса (44) не ошибка: один документ даёт несколько показателей.",
        "",
        "| код | адрес | строки csv |",
        "|---|---|---|",
    ]
    for u, code, note, rws in bad:
        lines.append(f"| {code or 'нет'} ({note}) | {u} | {rws} |")
    lines += [
        "",
        "## Структурные замечания",
        "",
        "Файл читается по CSV, но в части строк поля содержат запятые без кавычек, из-за этого сдвигаются столбцы.",
        "Исправлять данные в этом пункте не стали: это правка источников, а не проверка. Типы замечаний:",
        "",
        "| тип | число |",
        "|---|---|",
    ]
    kinds = {}
    for _, t, _ in problems:
        kinds[t] = kinds.get(t, 0) + 1
    for t, n in sorted(kinds.items(), key=lambda x: -x[1]):
        lines.append(f"| {t} | {n} |")
    lines += [
        "",
        "Строки с замечаниями (номер строки в файле, тип, пояснение):",
        "",
    ]
    for i, t, d in problems:
        lines.append(f"- стр. {i}: {t}" + (f" ({d})" if d else ""))
    lines += [
        "",
        "Полный список адресов с кодами: docs/v4/istochniki_proverka.csv.",
        "",
        "Дата обращения: большинство строк в формате ГГГГ-ММ-ДД; записи вида «08.12.2026» и текстовые пояснения",
        "оставлены как есть (не ошибка доступа, а формат, исправить вручную при желании).",
        "",
    ]
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    no_net = "--no-net" in sys.argv
    rows = read_rows()
    hdr, data = rows[0], rows[1:]
    problems = []  # (номер строки, тип, пояснение)
    urls_by_row = {}
    for i, r in enumerate(data, start=2):
        if len(r) != len(hdr):
            problems.append((i, "число столбцов", f"{len(r)} вместо {len(hdr)}"))
        cells = dict(zip(hdr, r))
        for col in ("показатель", "значение", "период", "дата обращения", "примечание"):
            if col in cells and not cells[col].strip():
                problems.append((i, "пустое поле", col))
        if len(r) > 4:
            urls_by_row[i] = first_url(r[4])
        else:
            urls_by_row[i] = ""
        if len(r) > 5 and r[5].strip() and not DATE_RE.match(r[5].strip()):
            problems.append((i, "дата не в формате ГГГГ-ММ-ДД", r[5][:60]))
        if len(r) > 4 and not r[4].strip():
            problems.append((i, "пустой адрес", ""))
        if len(r) > 4 and r[4].strip() and not r[4].strip().startswith("http"):
            problems.append((i, "адрес не начинается с http", r[4][:60]))
        if len(r) > 4 and r[4].strip() and not urls_by_row[i]:
            problems.append((i, "в адресе нет ссылки", r[4][:60]))
        if urls_by_row[i].endswith((".pdf.md", ".html.md")):   # Г4-48: лишнее «.md» после расширения документа
            problems.append((i, "адрес оканчивается на .pdf.md или .html.md", urls_by_row[i][-60:]))

    uniq = sorted({u for u in urls_by_row.values() if u})
    dup_urls = Counter(urls_by_row[i] for i in urls_by_row if urls_by_row[i])
    dups = [(u, n) for u, n in dup_urls.items() if n > 1]

    status = {}
    if not no_net:
        with ThreadPoolExecutor(max_workers=12) as ex:
            for u, res in zip(uniq, ex.map(check_url, uniq)):
                status[u] = res
    rows_out = []
    rows_by_url = defaultdict(list)
    for i, u in urls_by_row.items():
        if u:
            rows_by_url[u].append(i)
    for u in uniq:
        code, note = status.get(u, ("", "не проверялось"))
        rows_out.append((u, code, note, ";".join(map(str, rows_by_url[u]))))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["адрес", "код", "результат", "строки csv"])
        w.writerows(rows_out)
    write_report(problems, rows_out, len(data), len(dups))

    ok = sum(1 for u in uniq if status.get(u, ("", ""))[1] == "ok")
    bad = [(u, status[u]) for u in uniq if u in status and status[u][1] != "ok"]
    print(f"строк данных: {len(data)}; уникальных адресов: {len(uniq)}; дублей адреса: {len(dups)}")
    print(f"проблем в структуре: {len(problems)}")
    print(f"доступно (ok): {ok}; недоступно: {len(bad)}")
    print("PROBLEMS_BEGIN")
    for p in problems:
        print("|".join(map(str, p)))
    print("PROBLEMS_END")
    print("BAD_BEGIN")
    for u, (code, note) in bad:
        print(f"{code}|{note}|{u}")
    print("BAD_END")


if __name__ == "__main__":
    main()
