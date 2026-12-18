#!/usr/bin/env python3
"""Сверка чисел отчётов reports/v4/*.md с CSV-выгрузками расчётов (Т-9).

Источники (корпус): docs/v4/**/*.csv и data/results/*.csv. Популяцию (data/population) и калибровку
(data/calibration) не берём: это входы модели, и почти любое число совпало бы с ними.

Правила:
- число в тексте берётся как есть (запятая или точка как десятичный разделитель, пробелы как разряды);
- точность определяется числом знаков после запятой в тексте: «2,6» проверяется как 2,55-2,65;
- «тыс.», «млн», «млрд» умножают значение на 10^3, 10^6, 10^9; «%» допускает совпадение с долей (c * 100);
- годы 1900-2035, номера статей и пунктов (после «ст.», «п.», «пп.», «№», «стр.»), коды вида 12.1.4,
  нумерация строк и ссылки на файлы пропускаются;
- целые меньше 10 без единицы и без «%» не проверяются (шум: «2 этапа», «3 маршрута»); их число учтено в итогах;
- совпадение по значению, а не по смыслу: число может совпасть случайно. Отчёт перечисляет числа,
  которым в корпусе ничего не соответствует, их проверяет человек.

Запуск: python3 tools/cifry_sverka.py  (пишет docs/v4/cifry_sverka.md)
"""
from __future__ import annotations

import bisect
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_GLOBS = ["docs/v4/**/*.csv", "data/results/*.csv"]
REPORT_GLOB = "reports/v4/*.md"
OUT = ROOT / "docs/v4/cifry_sverka.md"

SCALE = {"тыс": 1e3, "млн": 1e6, "млрд": 1e9}
# число с разделителями разрядов (пробел, неразрывный пробел) и необязательной дробной частью
TOKEN = re.compile(r"(?<![\w.\-/#№])(\d+(?:[   ]\d{3})*(?:[.,]\d+)*)(?![\w])(?![.,]\w)")
REF_BEFORE = re.compile(r"(ст|п|пп|ч|абз|стр|гл|глава|раздел|приказ|пункт|статья|№|табл|рис)\.?\s*$", re.I)
YEAR_RANGE = (1900, 2035)
CSV_NUM = re.compile(r"-?\d+(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?")
# Выходы инструментов и CSV, цитирующие сами отчёты, в корпус не входят: число находит себя (В4-18 п. 2, Г4-37)
EXCLUDE_PREFIX = ("cifry", "citaty_")
EXCLUDE_NAMES = {"punktuaciya_pravki.csv"}
# Контроль силы совпадения (Г4-37 п. 2): подставное число x 1,0371 (для целых +1) и порог ложных совпадений класса
DECOY_FACTOR = 1.0371
FALSE_RATE_MAX = 0.05
CLASSES = [(100.0, "меньше 100"), (1e4, "от 100 до 10 000"), (1e6, "от 10 000 до 1 млн"), (float("inf"), "от 1 млн")]


def parse_num(s: str) -> float | None:
    """Число из ячейки CSV: пробелы и неразрывные пробелы убираем, запятую меняем на точку."""
    t = s.strip().replace(" ", "").replace(" ", "").replace(" ", "").rstrip("%")
    if not t:
        return None
    t = t.replace(",", ".")
    if t.count(".") > 1 or t.startswith("."):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def excluded(name: str) -> bool:
    return name.startswith(EXCLUDE_PREFIX) or name in EXCLUDE_NAMES


def line_values(line: str) -> list[float]:
    """Модули чисел строки CSV: по ячейкам (csv) и по тексту строки целиком (незакавыченные запятые, Т-2).

    Разбор только по строке склеивает соседние целые ячейки «96.5,8121863,50761644» в дробь, а только по ячейкам
    теряет «2,6» из ячеек со сдвигом столбцов: берём оба (В4-18 п. 1)."""
    out: list[float] = []
    try:
        cells = next(csv.reader([line]), [])
    except csv.Error:
        cells = []
    for cell in cells:
        v = parse_num(cell)
        if v is not None:
            out.append(abs(v))
    for m in CSV_NUM.finditer(line):
        v = parse_num(m.group(0))
        if v is not None:
            out.append(abs(v))
    return out


def corpus_files(root: Path, csv_globs: list[str] = CSV_GLOBS) -> list[Path]:
    files: list[Path] = []
    for g in csv_globs:
        # вывод П-2 цитирует числа отчётов, в корпус сверки он не входит (иначе каждое число находит себя)
        files.extend(f for f in sorted(root.glob(g)) if not excluded(f.name))
    seen, out = set(), []
    for f in files:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return out


class Corpus:
    """Отсортированные модули значений одного или нескольких CSV."""

    def __init__(self, pairs: list[tuple[float, str]]):
        pairs = sorted(pairs, key=lambda p: p[0])
        self.values = [p[0] for p in pairs]
        self.names = [p[1] for p in pairs]

    def has(self, v: float, tol: float) -> str | None:
        """Имя файла, если в корпусе есть значение в пределах tol от v, иначе None."""
        lo = bisect.bisect_left(self.values, v - tol)
        if lo < len(self.values) and self.values[lo] <= v + tol:
            return self.names[lo]
        return None


def load_file_values(root: Path, csv_globs: list[str] = CSV_GLOBS) -> dict[str, list[tuple[float, str]]]:
    by_file: dict[str, list[tuple[float, str]]] = {}
    for f in corpus_files(root, csv_globs):
        rel = str(f.relative_to(root))
        # Числа берём регулярным выражением по строкам, а не по ячейкам: в выгрузках есть незакавыченные
        # запятые внутри ячеек (сдвиг столбцов, Т-2), и разбор по ячейкам теряет «2,6» и «10%».
        vals: list[tuple[float, str]] = []
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                vals.extend((v, rel) for v in line_values(line))
        by_file[rel] = vals
    return by_file


def cited_files(md_text: str, by_file: dict) -> list[str]:
    """CSV, на которые ссылается отчёт: полный путь, имя файла или каталог (docs/v4/zerno/)."""
    cited = []
    for rel in by_file:
        name = rel.rsplit("/", 1)[-1]
        folder = rel.rsplit("/", 1)[0] + "/"
        # общие каталоги (docs/v4/, data/results/) не считаются ссылкой на конкретный файл
        folder_ok = folder not in ("docs/v4/", "docs/v3/", "data/results/") and folder in md_text
        if rel in md_text or name in md_text or folder_ok:
            cited.append(rel)
    return cited


@dataclass
class Number:
    line: int
    text: str       # как записано в отчёте
    value: float    # базовое значение без масштаба
    decimals: int
    scale: float
    percent: bool
    context: str


def strip_noise(line: str) -> str:
    """Убираем код в обратных кавычках и ссылки: там числа не данные."""
    line = re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), line)
    line = re.sub(r"https?://\S+", lambda m: " " * len(m.group(0)), line)
    return line


def extract_numbers(md_text: str) -> list[Number]:
    out: list[Number] = []
    in_fence = False
    for i, raw in enumerate(md_text.splitlines(), start=1):
        if raw.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if raw.lstrip().startswith("#"):
            continue  # заголовки: номера разделов («12.9», «12.1.4») не данные
        line = strip_noise(raw)
        # нумерация списка в начале строки: «1.», «2)»
        lead = re.match(r"^\s*(\d+)[.)]\s", line)
        lead_pos = lead.start(1) if lead else -1
        for m in TOKEN.finditer(line):
            tok = m.group(1)
            if m.start() == lead_pos:
                continue
            if len(re.findall(r"[.,]", tok)) > 1:
                continue  # код вида 12.1.4 или 1.2.3
            before = line[: m.start()]
            if REF_BEFORE.search(before):
                continue  # ссылка на норму
            num_str = tok.replace(" ", "").replace(" ", "").replace(" ", "")
            frac = ""
            if "," in num_str or "." in num_str:
                sep = "," if "," in num_str else "."
                num_str, frac = num_str.split(sep, 1)
            whole = int(num_str)
            if len(frac) == 0 and YEAR_RANGE[0] <= whole <= YEAR_RANGE[1]:
                continue  # год
            after = line[m.end():]
            scale = 1.0
            sc = re.match(r"\s*(тыс|млн|млрд)", after)
            if sc:
                scale = SCALE[sc.group(1)]
            percent = bool(re.match(r"\s*%", after))
            value = float(f"{whole}.{frac}" if frac else whole)
            if not sc and not percent and not frac and whole < 10:
                continue  # малые целые без единицы: шум
            ctx = raw.strip()
            if len(ctx) > 220:
                c0 = max(0, m.start() - 90)
                ctx = "…" + raw[c0:c0 + 200].strip() + "…"
            out.append(Number(i, tok, value, len(frac), scale, percent, ctx))
    return out


def check_number(n: Number, corpus: Corpus) -> str | None:
    """Файл, в котором найдено значение, или None.

    Пробуем масштаб из текста («млн») и без масштаба: CSV может хранить значения уже в млн.
    Для «%» допускаем совпадение с долей (0,12 и 12%)."""
    scales = [n.scale] if n.scale == 1.0 else [n.scale, 1.0]
    for sc in scales:
        base = n.value * sc
        tol = 0.5 * 10 ** (-n.decimals) * sc
        hit = corpus.has(base, tol * 1.000001 + 1e-12)
        if hit is None and n.percent:
            hit = corpus.has(base / 100, tol / 100 * 1.000001 + 1e-12)
        if hit:
            return hit
    return None


def targets(n: Number) -> list[tuple[float, float]]:
    """(значение, допуск) для сравнения с ячейками: масштаб текста и без него, для «%» ещё доля."""
    out: list[tuple[float, float]] = []
    for sc in ([n.scale] if n.scale == 1.0 else [n.scale, 1.0]):
        base = n.value * sc
        tol = 0.5 * 10 ** (-n.decimals) * sc * 1.000001 + 1e-12
        out.append((base, tol))
        if n.percent:
            out.append((base / 100, tol / 100))
    return out


def decoy(n: Number) -> Number:
    """Подставное число для контроля: x 1,0371 в пределах точности записи, для целых +1 (Г4-37 п. 2)."""
    if n.decimals == 0:
        v = n.value + 1
    else:
        v = round(n.value * DECOY_FACTOR, n.decimals)
        if v == n.value:
            v = n.value + 10 ** (-n.decimals)
    return Number(n.line, n.text, v, n.decimals, n.scale, n.percent, n.context)


def size_class(n: Number) -> int:
    v = abs(n.value * n.scale)
    for i, (hi, _) in enumerate(CLASSES):
        if v < hi:
            return i
    return len(CLASSES) - 1


class RowIndex:
    """Строки цитируемых CSV с номерами: нужны, чтобы проверить, что число и его «ключ» стоят в одной строке."""

    def __init__(self, root: Path, rels: list[str]):
        self.sorted: list[tuple[float, str, int]] = []
        self.rows: dict[tuple[str, int], list[float]] = {}
        for rel in rels:
            with (root / rel).open(encoding="utf-8", errors="replace") as fh:
                for ln, line in enumerate(fh, start=1):
                    vals = line_values(line)
                    if vals:
                        self.rows[(rel, ln)] = vals
                        self.sorted.extend((v, rel, ln) for v in vals)
        self.sorted.sort()
        self.keys = [x[0] for x in self.sorted]

    def rows_with(self, n: Number) -> set[tuple[str, int]]:
        found: set[tuple[str, int]] = set()
        for base, tol in targets(n):
            i = bisect.bisect_left(self.keys, base - tol)
            while i < len(self.keys) and self.keys[i] <= base + tol:
                found.add((self.sorted[i][1], self.sorted[i][2]))
                i += 1
        return found

    def same_row_key(self, n: Number, peers: list[Number]) -> bool:
        """В одной строке CSV с числом n стоит хотя бы одно другое число той же строки отчёта."""
        for key in self.rows_with(n):
            vals = self.rows[key]
            for p in peers:
                if any(abs(x - b) <= t for b, t in targets(p) for x in vals):
                    return True
        return False


def run(root: Path = ROOT, out: Path = OUT, report_glob: str | list[str] = REPORT_GLOB,
        csv_globs: list[str] = CSV_GLOBS, label: str = "этапа 12",
        corpus_desc: str = "docs/v4/**/*.csv и data/results/*.csv") -> dict:
    by_file = load_file_values(root, csv_globs)
    everything = Corpus([p for vals in by_file.values() for p in vals])
    globs = [report_glob] if isinstance(report_glob, str) else list(report_glob)
    reports = sorted({f for g in globs for f in root.glob(g)})
    prepared = []
    class_n = [0] * len(CLASSES)
    class_decoy = [0] * len(CLASSES)       # подставное найдено по значению
    class_decoy_rule = [0] * len(CLASSES)  # подставное прошло итоговое правило целиком (значение и строка CSV)
    for f in reports:
        text = f.read_text(encoding="utf-8")
        cited = cited_files(text, by_file)
        strong = Corpus([p for rel in cited for p in by_file[rel]])
        rows = RowIndex(root, cited) if cited else None
        nums = extract_numbers(text)
        by_line: dict[int, list[Number]] = {}
        for n in nums:
            by_line.setdefault(n.line, []).append(n)
        for n in nums:
            c = size_class(n)
            class_n[c] += 1
            d = decoy(n)
            if check_number(d, strong):
                class_decoy[c] += 1
                peers = [p for p in by_line[n.line] if p is not n]
                if rows and rows.same_row_key(d, peers):
                    class_decoy_rule[c] += 1
        prepared.append((f, cited, strong, nums))
    # доля подставных, прошедших правило ЦЕЛИКОМ: по ней решается, «сверено» ли класс величины (Г4-37, аудитор 4)
    rates = [class_decoy_rule[i] / class_n[i] if class_n[i] else 0.0 for i in range(len(CLASSES))]
    per_file = []
    for f, cited, strong, nums in prepared:
        rows = RowIndex(root, cited) if cited else None
        by_line: dict[int, list[Number]] = {}
        for n in nums:
            by_line.setdefault(n.line, []).append(n)
        ok_strong, shaky, weak, none = [], [], [], []
        for n in nums:
            if check_number(n, strong):
                peers = [p for p in by_line[n.line] if p is not n]
                # итоговое правило: значение найдено, ключ в той же строке CSV, и класс величины прошёл контроль
                # подставным числом по этому же правилу (доля ниже порога)
                if rates[size_class(n)] < FALSE_RATE_MAX and rows and rows.same_row_key(n, peers):
                    ok_strong.append(n)
                else:
                    shaky.append(n)
                continue
            other = check_number(n, everything)
            if other:
                weak.append((n, other))
            else:
                none.append(n)
        per_file.append({"name": f.name, "n": len(nums), "strong": ok_strong, "shaky": shaky,
                         "weak": weak, "none": none, "cited": cited})
    stats = {"classes": [(CLASSES[i][1], class_n[i], class_decoy[i], class_decoy_rule[i], rates[i])
                         for i in range(len(CLASSES))]}
    write_report(out, root, everything, per_file, len(by_file), label, corpus_desc, stats)
    total = sum(p["n"] for p in per_file)
    strong_n = sum(len(p["strong"]) for p in per_file)
    shaky_n = sum(len(p["shaky"]) for p in per_file)
    weak_n = sum(len(p["weak"]) for p in per_file)
    return {"reports": len(reports), "numbers": total, "in_cited_csv": strong_n, "shaky": shaky_n,
            "only_in_other_csv": weak_n, "no_source": total - strong_n - shaky_n - weak_n,
            "csv_files": len(by_file), "corpus_cells": len(everything.values)}


def write_report(out: Path, root: Path, corpus: Corpus, per_file, n_files: int,
                 label: str = "этапа 12", corpus_desc: str = "docs/v4/**/*.csv и data/results/*.csv",
                 stats: dict | None = None) -> None:
    tot = {k: sum(len(p[k]) for p in per_file) for k in ("strong", "shaky", "weak", "none")}
    total = sum(p["n"] for p in per_file)
    title_tag = "(Т-9)" if label == "этапа 12" else "(Т-24)"
    lines = [
        f"# Сверка чисел отчётов {label} с CSV {title_tag}",
        "",
        "Статус: автоматическая сверка, ждёт аудита. Числа и отчёты не менялись.",
        "",
        "Скрипт: tools/cifry_sverka.py (тест tests/test_cifry_sverka.py, make test).",
        f"Корпус: {corpus_desc} ({n_files} файлов, {len(corpus.values)} числовых ячеек). "
        "Популяция (data/population) и калибровка (data/calibration) не входят: это входы модели.",
        "",
        "Порядок проверки: сначала в CSV, на которые ссылается сам отчёт (полный путь, имя файла или каталог). "
        "Если там нет, то во всём корпусе: такое совпадение слабое, для малых чисел оно почти всегда случайно.",
        "Правила разбора: точность по числу знаков в тексте, «тыс» / «млн» / «млрд» и «%» учитываются; годы 1900-2035, "
        "ссылки на нормы («ст.», «п.», «пп.», «№») и коды (12.1.4) не проверяются; целые меньше 10 без единицы "
        "не проверяются.",
        "",
        "Совпадение означает равенство значения, не смысла. Число без источника не обязательно ошибочно: часть из "
        "них это суммы, доли, разности или округления расчёта, которых нет в CSV как готовой ячейки. Такие числа "
        "проверяются по расчёту, а не исправляются здесь.",
        "",
        f"Итого: отчётов {len(per_file)}, чисел проверено {total}, сверено в цитируемых CSV {tot['strong']}, "
        f"совпало, но слабо {tot['shaky']}, только в другом CSV (слабое) {tot['weak']}, без источника {tot['none']}.",
        "",
        "Сила совпадения (Г4-37, В4-18): итоговое правило «сверено»: значение найдено в цитируемом CSV, в той же "
        "строке CSV стоит другое число той же строки отчёта (ключ: субъект, показатель) и класс величины прошёл "
        "контроль: подставное число, пропущенное через это же правило целиком, проходит ниже "
        f"{int(FALSE_RATE_MAX * 100)}% чисел класса. Иначе «совпало, но слабо»: такие числа "
        "не считаются сверенными, их проверяет человек по расчёту (ни П-2, ни эта сверка их не подтверждает). "
        "Из корпуса исключены выходы инструментов (файлы cifry*) и CSV, цитирующие отчёты (citaty_*, punktuaciya_pravki.csv). "
        "Строки CSV разбираются и по ячейкам, и по тексту строки.",
        "",
    ]
    if stats:
        lines += ["Контроль: подставное число (x 1,0371 в пределах записи, для целых +1) ищется в тех же цитируемых CSV; "
                  "доля найденных подставных показывает, как часто совпадение значения случайно.", "",
                  "| Класс величины | Чисел | Подставное найдено по значению | Подставное прошло итоговое правило | Доля (итоговое правило) | Класс |",
                  "|---|---|---|---|---|---|"]
        for name, n_, d_, dr_, r_ in stats["classes"]:
            verdict = "сверено допустимо" if r_ < FALSE_RATE_MAX else "только «слабо»"
            lines.append(f"| {name} | {n_} | {d_} | {dr_} | {r_ * 100:.1f}% | {verdict} |")
        lines.append("")
    lines += [
        "## По файлам",
        "",
        "| Отчёт | Чисел | Сверено | Совпало, но слабо | Только в другом CSV | Без источника | Цитируемые CSV |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in per_file:
        cit = ", ".join(sorted(set(p["cited"]))) or "нет"
        lines.append(f"| {p['name']} | {p['n']} | {len(p['strong'])} | {len(p['shaky'])} | {len(p['weak'])} | "
                     f"{len(p['none'])} | {cit} |")
    lines += ["", "## Числа без источника", ""]
    for p in per_file:
        if not p["none"]:
            continue
        lines += [f"### {p['name']}", "", "| Строка | Число | Ед. | Контекст |", "|---|---|---|---|"]
        for x in p["none"]:
            lines.append(f"| {x.line} | {x.text} | {_unit(x)} | {x.context.replace('|', chr(92) + '|')} |")
        lines.append("")
    lines += ["## Совпало, но слабо (не сверено)", ""]
    for p in per_file:
        if not p["shaky"]:
            continue
        lines += [f"### {p['name']}", "", "| Строка | Число | Ед. | Контекст |", "|---|---|---|---|"]
        for x in p["shaky"]:
            lines.append(f"| {x.line} | {x.text} | {_unit(x)} | {x.context.replace('|', chr(92) + '|')} |")
        lines.append("")
    lines += ["## Совпадения только в другом CSV (слабые)", ""]
    for p in per_file:
        if not p["weak"]:
            continue
        lines += [f"### {p['name']}", "", "| Строка | Число | Ед. | Совпало в | Контекст |", "|---|---|---|---|---|"]
        for x, where in p["weak"]:
            lines.append(f"| {x.line} | {x.text} | {_unit(x)} | {where} | {x.context.replace('|', chr(92) + '|')} |")
        lines.append("")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _unit(x: Number) -> str:
    unit = {1e3: "тыс", 1e6: "млн", 1e9: "млрд"}.get(x.scale, "")
    if x.percent:
        unit = (unit + " %").strip()
    return unit


# Г4-63: реестр находок docs/v3/nahodki.md входит в публикацию 1 и сверяется вместе с отчётами
V3_REPORT_GLOB = ["reports/v3/*.md", "docs/v3/nahodki.md"]
V3_CSV_GLOBS = ["docs/v3/**/*.csv", "data/results/*.csv"]
V3_OUT = ROOT / "docs/v3/cifry_sverka.md"


def run_v3(root: Path = ROOT, out: Path = V3_OUT) -> dict:
    """Та же сверка для публикации 1 (Т-24): отчёты reports/v3, корпус docs/v3 и data/results."""
    return run(root=root, out=out, report_glob=V3_REPORT_GLOB, csv_globs=V3_CSV_GLOBS,
               label="публикации 1", corpus_desc="docs/v3/**/*.csv и data/results/*.csv")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    print(run_v3() if args[:1] == ["v3"] else run())
    return 0


if __name__ == "__main__":
    sys.exit(main())
