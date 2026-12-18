#!/usr/bin/env python3
"""П-2: числа отчётов публикации 1 без источника (Т-24, docs/v3/cifry_sverka.md): вывод из чисел того же места.

Для каждого числа без источника ищем вывод из других чисел того же отчёта в окне строк (та же строка, для таблицы
та же строка таблицы, для текста ±2 строки) и констант норм (МРП 4 325, МЗП 85 000 тг, sources/budget2026_rus.txt ст. 7 пп. 1), 4)):
сумма, разность, произведение, доля a/b (для «%» ещё и a/b×100), число от процентов (a×p/100), округление.
Допуск: половина единицы последнего знака числа в тексте (масштаб «тыс/млн/млрд» учтён).
Контроль: тот же поиск для числа, сдвинутого на 37, 53, 71 единицу последнего знака. Нашлось на контроле столько же
или больше: совпадение случайно, число остаётся «не выведено».
Без подбора по ячейкам CSV (Т-23 показал, что при тысячах ячеек пара находится всегда).

Не числа: дата «25.02», код формы «700.01», номер строки формы «9431», номер раздела «11.42» (контекст со словами
«форма», «строки», «п.», «раздел», «пункт», «приказ» рядом или формат дд.мм) помечаются «не данные».

Результат: docs/v3/cifry_bez_istochnika.csv и .md. Отчёты не менялись. «Выведено» выводит автор правки по формуле в
строке, но человек её не проверял: всё идёт «на аудит» (аудитор 4).
Запуск: python3 tools/cifry_bez_istochnika.py
"""
from __future__ import annotations

import ast
import csv
import itertools
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import cifry_sverka as cs  # noqa: E402

OUT_CSV = ROOT / "docs/v3/cifry_bez_istochnika.csv"
OUT_MD = ROOT / "docs/v3/cifry_bez_istochnika.md"
SHIFTS = (37, 53, 71)
CONSTS = {"МРП": 4325.0, "МЗП": 85000.0}
# первая половина отчётов по алфавиту (исполнитель 4); вторая половина у исполнителя 6
HALF = ["admin", "byremya", "chasy_form", "chuvstvitelnost", "cifra", "dohody_vne_nagruzki", "gorizont", "graf",
        "graf_akty", "indexaciya", "indexaciya_poln", "itog", "karta_obryvov", "kfh_porog"]
# вторая половина (исполнитель 6); запуск: python3 tools/cifry_bez_istochnika.py 2
HALF2 = ["koap_sostavy", "kpn_priznaki", "krivye", "masshtab", "mutanty", "mutanty_polnye", "povedenie", "predelnye",
         "raspredelenie", "regiony", "regiony_poln", "sankcii", "semya", "sravnenie"]
NOT_DATA = re.compile(r"(форм|строк|п\.|пп\.|ст\.|раздел|пункт|приказ|№|коды?\b|код\b|прилож|гл\.|глав|этап|Н\d|Р\d|Б\d|А\d|В\d|Г\d)", re.I)


def is_not_data(n: cs.Number, line_text: str) -> str | None:
    tok = n.text
    if re.fullmatch(r"1[0-2]\.\d{2}", tok) and not n.percent and not n.scale != 1.0 and re.search(re.escape(tok) + r"[),;]", line_text):
        return "код пункта плана (этап 11)"
    if re.fullmatch(r"\d{3}\.\d{2}", tok) and re.search(r"(форм\w*|приложени\w*)[^.]{0,40}$", line_text[:line_text.find(tok)]):
        return "код формы"
    if re.fullmatch(r"\d{1,2}\.\d{2}", tok):
        # дата дд.мм: день до 31, месяц 01-12
        d, m = tok.split(".")
        if 1 <= int(d) <= 31 and 1 <= int(m) <= 12 and re.search(r"(до|с|на|по|к|от)\s+" + re.escape(tok), line_text):
            return "дата"
        i = line_text.find(tok)
        near = line_text[max(0, i - 40): i + len(tok) + 15]
        if NOT_DATA.search(near):
            return "код формы, номер раздела или пункта"
    i = line_text.find(tok)
    near = line_text[max(0, i - 30): i]
    if re.fullmatch(r"\d{4}", tok.replace(" ", "")) and re.search(r"(строк\w*|№|код\w*)\s*[\d\s,\-–и]*$", near):
        return "номер строки формы или код"
    return None


def full_number(n: cs.Number, line_text: str) -> cs.Number | None:
    """Токен, отрезанный разбором Т-24 от своих разрядов (в «-24 042 312» остаётся «042 312»): возвращает полное число."""
    if n.scale != 1.0 or n.percent:
        return None
    for m in re.finditer(r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:,\d+)?", line_text):
        if m.group(0).endswith(n.text) and m.group(0) != n.text and n.text[:1].isdigit():
            if re.match(r"\s*(тыс|млн|млрд|%)", line_text[m.end():]):
                return None
            digits = re.sub(r"\D", "", m.group(0).split(",")[0])
            frac = m.group(0).split(",")[1] if "," in m.group(0) else ""
            val = float(f"{digits}.{frac}" if frac else digits)
            return cs.Number(n.line, m.group(0), val, len(frac), 1.0, False, n.context)
    return None


def operands(lines: list[str], idx: int, win: int, sourced) -> list[tuple[float, str]]:
    """Операнды: только числа с источником (в CSV) и константы норм. Число без источника не выводится из числа без
    источника: иначе a+b=c, c-a=b замыкается по кругу и ничего не доказывает."""
    out: list[tuple[float, str]] = []
    for j in range(max(0, idx - win), min(len(lines), idx + win + 1)):
        for k in cs.extract_numbers(lines[j]):
            if not sourced(k):
                continue
            out.append((k.value * k.scale, f"{k.text}{' ' + _u(k) if _u(k) else ''}"))
            if k.percent:
                out.append((k.value / 100.0, f"{k.text}%"))
    for name, v in CONSTS.items():
        out.append((v, name))
    # без дублей по значению
    seen = {}
    for v, s in out:
        seen.setdefault(round(v, 9), (v, s))
    return list(seen.values())


def table_block(lines: list[str], idx: int) -> range:
    """Строки той же таблицы Markdown (подряд идущие строки, начинающиеся с «|»), для строки вне таблицы - только она сама."""
    if not lines[idx].lstrip().startswith("|"):
        return range(idx, idx + 1)
    a = idx
    while a > 0 and lines[a - 1].lstrip().startswith("|"):
        a -= 1
    b = idx
    while b + 1 < len(lines) and lines[b + 1].lstrip().startswith("|"):
        b += 1
    return range(a, b + 1)


def operands_row(lines: list[str], idx: int, target: cs.Number) -> list[tuple[float, str]]:
    """Операнды второго прохода (аудитор 4, запуск 20): все числа той же строки и строк той же таблицы, в том числе без источника,
    плюс коэффициент 2 (удвоение). Вывод остаётся «на аудит»: операнды сами проверяются отдельно, источником он не служит."""
    out: list[tuple[float, str]] = []
    for j in table_block(lines, idx):
        for k in cs.extract_numbers(lines[j]):
            if j == idx and k.text == target.text and k.line == target.line and k.context == target.context:
                continue
            out.append((k.value * k.scale, f"{k.text}{' ' + _u(k) if _u(k) else ''}"))
            if k.percent:
                out.append((k.value / 100.0, f"{k.text}%"))
    out.append((2.0, "2"))
    seen = {}
    for v, t in out:
        seen.setdefault(round(v, 9), (v, t))
    return list(seen.values())


def _u(k: cs.Number) -> str:
    return {1e3: "тыс", 1e6: "млн", 1e9: "млрд"}.get(k.scale, "")


def mixed_kinds(formula: str) -> bool:
    """Сумма или разность, где одни операнды проценты, другие нет (метка сценария «9%» сложена с величиной): не вывод."""
    if " x " in formula or " / " in formula:
        return False
    parts = re.split(r" [+-] ", formula)
    if len(parts) < 2:
        return False
    return len({p.strip().endswith("%") for p in parts}) > 1


def derive(target: float, tol: float, ops: list[tuple[float, str]], percent: bool, exclude: float) -> list[str]:
    hits: list[str] = []
    ops = [o for o in ops if abs(o[0] - exclude) > 1e-9]
    tg = [(target, "")]
    if percent:
        tg.append((target / 100.0, "доля"))
    for (a, sa), (b, sb) in itertools.combinations(ops, 2):
        for t, tag in tg:
            tt = tol if not tag else tol / 100.0
            if abs(a + b - t) <= tt:
                hits.append(f"{sa} + {sb}")
            if abs(a - b - t) <= tt:
                hits.append(f"{sa} - {sb}")
            if abs(b - a - t) <= tt:
                hits.append(f"{sb} - {sa}")
            if abs(a * b - t) <= tt:
                hits.append(f"{sa} x {sb}")
            if b and abs(a / b - t) <= tt:
                hits.append(f"{sa} / {sb}")
            if a and abs(b / a - t) <= tt:
                hits.append(f"{sb} / {sa}")
    if not hits:
        for combo in itertools.combinations(ops, 3):
            tt = tol
            if abs(sum(c[0] for c in combo) - target) <= tt:
                hits.append(" + ".join(c[1] for c in combo))
    return [h for h in hits if not mixed_kinds(h)]


# CSV, появившиеся после Т-24 и цитирующие текст отчётов (правки цитат, пунктуации, свой вывод): в корпус не входят,
# иначе каждое число «находит себя» в цитате собственной строки
EXCLUDE_CSV = {"docs/v3/cifry_bez_istochnika.csv", "docs/v3/punktuaciya_pravki.csv", "docs/v3/citaty_razmetka.csv",
               "docs/v3/citaty_pravki.csv", "docs/v3/citaty_razmetka_chet.csv", "docs/v3/cifry_bez_istochnika_nahodki.csv"}


def column_sums(root: Path, files) -> dict[int, list[str]]:
    """Суммы столбцов CSV (все значения и только положительные), округлённые до целого: сумма -> «файл: столбец (сумма / сумма положительных)».
    Только столбцы, где число во всех непустых ячейках. Вывод «сумма столбца» остаётся «на аудит» (В4-22, kpn_priznaki.md: фонд оплаты 30 ТОО = сумма
    столбца «фонд_оплаты» data/results/v3_kpn_invalidnost.csv)."""
    idx: dict[int, list[str]] = {}
    for rel in files:
        f = root / rel
        if not f.is_file() or f.stat().st_size > 3_000_000:
            continue
        try:
            with f.open(encoding="utf-8", newline="") as fh:
                data = list(csv.reader(fh))
        except Exception:
            continue
        if len(data) < 3:
            continue
        head, body = data[0], data[1:]
        for c, name in enumerate(head):
            vals = []
            for r in body:
                if c >= len(r) or r[c].strip() == "":
                    continue
                try:
                    vals.append(float(r[c].replace(" ", "").replace(",", ".")))
                except ValueError:
                    vals = None
                    break
            if not vals or len(vals) < 3:
                continue
            for kind, v in (("сумма", sum(vals)), ("сумма положительных", sum(x for x in vals if x > 0))):
                if not math.isfinite(v) or abs(v) >= 1e15:
                    continue
                k = round(v)
                if abs(k) >= 1000:
                    idx.setdefault(k, []).append(f"{rel}: {name} ({kind})")
    return idx


def run(root: Path = ROOT, names: list[str] = HALF, base: str = "reports/v3", only_strong: bool = False) -> list[dict]:
    """only_strong: пропускаем только числа, найденные в цитируемых CSV (режим реестра находок, Г4-63): совпадения «только в другом CSV» тоже разбираются."""
    by_file = {k: v for k, v in cs.load_file_values(root, cs.V3_CSV_GLOBS).items() if k not in EXCLUDE_CSV}
    everything = cs.Corpus([p for v in by_file.values() for p in v])
    rows: list[dict] = []
    tindex = build_text_index(root)
    sums = column_sums(root, sorted(by_file))
    for name in names:
        path = root / base / f"{name}.md"
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        cited = cs.cited_files(text, by_file)
        strong = cs.Corpus([p for rel in cited for p in by_file[rel]])
        for n in cs.extract_numbers(text):
            if cs.check_number(n, strong) or (not only_strong and cs.check_number(n, everything)):
                continue
            line_text = lines[n.line - 1]
            frag = full_number(n, line_text)
            if frag is not None and frag.text != n.text:
                orig = n.text
                n = frag
                if cs.check_number(n, strong) or (not only_strong and cs.check_number(n, everything)):
                    rows.append({"отчёт": f"{name}.md", "строка": n.line, "число": orig, "ед": cs._unit(n),
                                 "статус": f"артефакт разбора Т-24: фрагмент числа {n.text}, полное число есть в CSV",
                                 "формула": "", "контекст": n.context})
                    continue
            nd = is_not_data(n, line_text)
            row = {"отчёт": f"{name}.md", "строка": n.line, "число": n.text, "ед": cs._unit(n), "статус": "", "формула": "",
                   "контекст": n.context}
            if nd:
                row["статус"] = f"не данные: {nd}"
                rows.append(row)
                continue
            win = 0 if line_text.lstrip().startswith("|") else 2
            ops = operands(lines, n.line - 1, win, lambda k: bool(cs.check_number(k, everything)))
            target = n.value * n.scale
            tol = 0.5 * 10 ** (-n.decimals) * n.scale * 1.000001 + 1e-12
            hits = derive(target, tol, ops, n.percent, target)
            ctrl = 0
            for s in SHIFTS:
                t2 = (n.value + s * 10 ** (-n.decimals)) * n.scale
                ctrl += len(derive(t2, tol, ops, n.percent, t2))
            ctrl /= len(SHIFTS)
            row["где ещё"] = where_else(n, f"{base}/{name}.md", tindex)
            row["совпадений"] = len(hits)
            row["контроль"] = f"{ctrl:.1f}"
            if row["где ещё"]:
                row["статус"] = "найдено дословно в другом файле, на аудит"
                row["формула"] = row["где ещё"]
            elif hits and len(set(hits)) <= 3 and ctrl == 0:
                row["статус"] = "выведено из чисел той же строки, на аудит"
                row["формула"] = "; ".join(sorted(set(hits)))
            else:
                ops2 = operands_row(lines, n.line - 1, n)
                hits2 = derive(target, tol, ops2, n.percent, target)
                ctrl2 = sum(len(derive((n.value + sh * 10 ** (-n.decimals)) * n.scale, tol, ops2, n.percent,
                                       (n.value + sh * 10 ** (-n.decimals)) * n.scale)) for sh in SHIFTS) / len(SHIFTS)
                tgt = round(target)
                csum = sums.get(tgt, []) if n.decimals == 0 and n.scale == 1.0 and not n.percent and abs(tgt) >= 10000 else []
                cctrl = sum(len(sums.get(tgt + sh, [])) for sh in SHIFTS) / len(SHIFTS)
                if csum and cctrl == 0 and len(csum) <= 3:
                    row["статус"] = "выведено: сумма столбца CSV, на аудит"
                    row["формула"] = "; ".join(csum)
                    row["контроль"] = f"{cctrl:.1f}"
                elif hits2 and len(set(hits2)) <= 3 and ctrl2 == 0:
                    row["статус"] = "выведено из чисел той же строки или таблицы (операнды без источника), на аудит"
                    row["формула"] = "; ".join(sorted(set(hits2)))
                    row["контроль"] = f"{ctrl2:.1f}"
                else:
                    row["статус"] = "не выведено, на аудит"
                    row["формула"] = "; ".join(sorted(set(hits))[:3])
            rows.append(row)
    return rows


SEARCH_DIRS = ["docs", "data/results", "nk", "tests", "tools", "sources/budget2026_rus.txt"]
SKIP_NAMES = {"cifry_bez_istochnika.py", "cifry_bez_istochnika.csv", "cifry_bez_istochnika_nahodki.csv", "cifry_bez_istochnika.md", "cifry_sverka.md", "cifry_vyvod.csv", "cifry_vyvod.md",
              # файлы, цитирующие текст самих отчётов публикации 1: число «находит себя» в собственной цитате
              "punktuaciya_pravki.csv", "citaty_razmetka.csv", "citaty_razmetka_chet.csv", "citaty_razmetka.md", "citaty_pravki.csv",
              "citaty_proverka.md", "journal_6.md",
              # собственный тест: числа-примеры из отчётов (П-2, аудитор 4, запуск 21)
              "test_cifry_bez_istochnika.py"}


def build_text_index(root: Path) -> dict[str, list[str]]:
    """Число-токен (цифры без пробелов, десятичная точка) -> файлы репозитория, где оно записано. Только csv, py и txt (sources):
    аудиты, журналы, PLAN и состояния (md, json) источником не считаются (аудитор 4, запуск 20)."""
    idx: dict[str, list[str]] = {}
    tok = re.compile(r"\d[\d.,]*\d")
    for d in SEARCH_DIRS:
        base = root / d
        files = [base] if base.is_file() else sorted(base.rglob("*")) if base.exists() else []
        for f in files:
            if not f.is_file() or f.suffix not in (".csv", ".txt", ".py") or f.name in SKIP_NAMES or f.name.startswith("audit"):
                continue
            if f.stat().st_size > 6_000_000:
                continue
            t = f.read_text(encoding="utf-8", errors="replace")
            rel = str(f.relative_to(root))
            if f.suffix == ".py":
                # П-2 (аудитор 4, запуск 21): в py засчитываются только числовые константы исполняемого кода (присваивание,
                # аргумент, assert, элемент литерала), не комментарии, docstring и строковые литералы (копии текста)
                for m in py_numeric_tokens(t):
                    idx.setdefault(m, []).append(rel)
                continue
            t = re.sub(r"(?<=\d)[\s\u00a0\u202f](?=\d{3}(?!\d))", "", t)
            for m in set(tok.findall(t)):
                idx.setdefault(m.replace(",", "."), []).append(rel)
    return idx


def py_numeric_tokens(src: str) -> set[str]:
    """Числовые константы (int, float) исполняемого кода Python как токены индекса: «17679291», «29.75». Строки не берутся."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            v = abs(node.value)
            if isinstance(v, float):
                out.add(f"{v:.12g}")
                if v == int(v):
                    out.add(str(int(v)))
            else:
                out.add(str(v))
    return out


def where_else(n: cs.Number, report_rel: str, index: dict[str, list[str]]) -> str:
    """Где число записано дословно в других файлах (только от 4 цифр, короткие дают случайные совпадения)."""
    tk = re.sub(r"[\s\u00a0\u202f]", "", n.text).replace(",", ".")
    if len(re.sub(r"\D", "", tk)) < 4:
        return ""
    found = [r for r in index.get(tk, []) if r != report_rel]
    return "; ".join(found[:3])


COLS = ["отчёт", "строка", "число", "ед", "статус", "формула", "где ещё", "совпадений", "контроль", "контекст"]


def write(rows: list[dict], csv_path: Path = OUT_CSV, md: Path = OUT_MD, keep_other: bool = False, nahodki: bool = False) -> dict:
    """keep_other: строки отчётов, которых нет в rows, сохраняются из существующего файла (две половины)."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    if keep_other and csv_path.exists():
        mine = {r["отчёт"] for r in rows}
        with csv_path.open(encoding="utf-8", newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if r["отчёт"] not in mine] + rows
        order = {n + ".md": i for i, n in enumerate(sorted(HALF + HALF2))}
        rows.sort(key=lambda r: (order.get(r["отчёт"], 99), int(r["строка"])))
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, COLS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            r.setdefault("совпадений", "")
            r.setdefault("контроль", "")
            w.writerow(r)
    cnt = {"всего": len(rows),
           "не данные": sum(r["статус"].startswith("не данные") for r in rows),
           "выведено": sum(r["статус"].startswith("выведено") for r in rows),
           "найдено в другом файле": sum(r["статус"].startswith("найдено") for r in rows),
           "не выведено": sum(r["статус"].startswith("не выведено") for r in rows)}
    write_md(rows, cnt, md, nahodki)
    return cnt


def write_md(rows: list[dict], cnt: dict, md: Path, nahodki: bool = False) -> None:
    per: dict[str, dict[str, int]] = {}
    for r in rows:
        k = ("не данные" if r["статус"].startswith("не данные") else "артефакт разбора" if r["статус"].startswith("артефакт")
             else "найдено" if r["статус"].startswith("найдено") else "выведено" if r["статус"].startswith("выведено")
             else "не выведено")
        per.setdefault(r["отчёт"], {}).setdefault(k, 0)
        per[r["отчёт"]][k] += 1
    kinds = ["не данные", "артефакт разбора", "найдено", "выведено", "не выведено"]
    art = sum(r["статус"].startswith("артефакт") for r in rows)
    lines = [
        "# Числа публикации 1 без источника: первая половина отчётов (П-2, исполнитель 4)",
        "",
        "Статус: автоматическая проверка, ждёт аудита (аудитор 4). Отчёты reports/v3 не менялись. Скрипт: tools/cifry_bez_istochnika.py, "
        "тест tests/test_cifry_bez_istochnika.py, таблица docs/v3/cifry_bez_istochnika.csv. Вторую половину отчётов (kpn_priznaki ... sravnenie) "
        "делает исполнитель 6.",
        "",
        f"Охват: 14 отчётов (admin ... kfh_porog), чисел без источника в Т-24: {cnt['всего']}.",
        "",
        "Как проверялось, по порядку:",
        "",
        "1. Не данные: дата (25.02), код формы (700.01), номер строки формы (9431), код пункта плана (11.42).",
        f"2. Артефакт разбора Т-24: {art} чисел. Разбор Т-24 отрезал от числа с минусом его начало («-24 042 312» дало «042 312»). "
        "Полное число восстановлено по строке и найдено в CSV, к источнику претензий нет.",
        "3. Вывод из чисел той же строки или таблицы, которые сами имеют источник, и констант норм (МРП 4 325, МЗП 85 000): сумма, разность, "
        "произведение, доля, процент. Контроль: то же для числа, сдвинутого на 37, 53, 71 единицу последнего знака. "
        "Числа без источника друг из друга не выводятся (иначе a+b=c и c-a=b замыкаются по кругу).",
        "4. Дословная запись числа (от 4 цифр) в файлах csv, py и txt из docs/, data/results, nk/, tests/, tools/, sources/budget2026_rus.txt; md и json (аудиты, журналы, PLAN, состояния) не считаются источником. "
        "Кроме самого отчёта и других отчётов reports/. Это источник только по совпадению записи: расчёт и смысл не проверены, подбор по ячейкам не делался "
        "(Т-23: при тысячах ячеек пара находится всегда).",
        "5. Остальное: «не выведено, на аудит».",
        "",
        "## По отчётам",
        "",
        "| Отчёт | " + " | ".join(kinds) + " |",
        "|---|" + "---|" * len(kinds),
    ]
    for rep in sorted(per):
        lines.append(f"| {rep} | " + " | ".join(str(per[rep].get(k, 0)) for k in kinds) + " |")
    lines += ["", "Итого: " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + ".", "",
              "## Не выведено (на аудит)", "",
              "Это числа, которые есть в отчёте и не найдены ни в CSV, ни дословно в других файлах, ни выведены. Часть из них "
              "это пересчёт в тексте (процент, умножение на 3 по верхней оценке), часть ячейки таблиц, цитирующих другой CSV с "
              "иным округлением. Автор отчёта должен дать формулу или таблицу, пока аудитор не подтвердит, отчёт не правится.", "",
              "| Отчёт | Строка | Число | Контекст |", "|---|---|---|---|"]
    for r in rows:
        if r["статус"].startswith("не выведено"):
            lines.append(f"| {r['отчёт']} | {r['строка']} | {r['число']} | {r['контекст'][:140].replace('|', '/')} |")
    lines += ["", "## Выведено", "", "| Отчёт | Строка | Число | Формула |", "|---|---|---|---|"]
    for r in rows:
        if r["статус"].startswith("выведено"):
            lines.append(f"| {r['отчёт']} | {r['строка']} | {r['число']} | {r['формула']} |")
    lines.append("")
    if nahodki:
        lines[0] = "# Числа реестра находок docs/v3/nahodki.md без источника (Г4-63 п. 2, исполнитель 6)"
        lines[2] = ("Статус: автоматическая проверка, ждёт аудита (аудитор 4). docs/v3/nahodki.md не менялся. Скрипт: "
                    "`python3 tools/cifry_bez_istochnika.py 3`, таблица docs/v3/cifry_bez_istochnika_nahodki.csv. "
                    "Разбираются числа, не найденные в цитируемых CSV: «без источника» и «только в другом CSV» (1 115 = 652 + 463 "
                    "по сверке docs/v3/cifry_sverka.md, строка nahodki.md). Правила те же, что у третьего прохода П-2.")
        lines[4] = f"Охват: числа реестра находок, подлежащие разбору: {cnt['всего']}."
    md.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["3"]:
        # Г4-63 п. 2: реестр находок docs/v3/nahodki.md, отдельный вывод (252 + 176 + 3 половины отчётов не меняются)
        rows = run(names=["nahodki"], base="docs/v3", only_strong=True)
        cnt = write(rows, csv_path=ROOT / "docs/v3/cifry_bez_istochnika_nahodki.csv",
                    md=ROOT / "docs/v3/cifry_bez_istochnika_nahodki.md", nahodki=True)
        print(cnt)
        return 0
    second = args[:1] == ["2"]
    rows = run(names=HALF2 if second else HALF)
    cnt = write(rows, keep_other=second)
    print(cnt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
