#!/usr/bin/env python3
"""Т-23: проверка 77 чисел без источника из docs/v4/cifry_sverka.md.

Вопрос: получается ли число из ячеек цитируемых CSV суммой, разностью, долей (a/b) или округлением.
Цитируемые CSV берём теми же правилами, что tools/cifry_sverka.py (ссылка в отчёте по полному пути,
имени файла или каталогу). Корпус всей выгрузки не перебирается: это слишком много случайных совпадений.

Проверки для числа X (с учётом масштаба «тыс/млн/млрд» и «%»; точность из текста):
- сумма:    a + b = X (пары ячеек, без повтора);
- разность: a - b = X;
- доля:     a / b = X (для «%» также X/100), b > 0.
Допуск: половина единицы последнего знака числа в тексте.

Контроль: тот же поиск для X, сдвинутого на 37, 53 и 71 единицу последнего знака. Если на контроле
совпадений столько же или больше, чем на X, совпадение не считается указанием на вывод.

Результат (docs/v4/cifry_vyvod.md и .csv): для каждого из 77 чисел колонка «вывод»:
- «кандидат, проверить вручную: ...», если пар от одной до трёх и контрольные сдвиги их не дают;
- «не выведено» во всех остальных случаях (совпадений нет, их много или они есть и на контроле).
Кандидат не доказательство: пара ячеек подбирается по значению. Вывод подтверждает человек по контексту.
Числа и отчёты не меняются.

Запуск: python3 tools/cifry_vyvod.py
"""
from __future__ import annotations

import bisect
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import cifry_sverka as cs  # noqa: E402

OUT_MD = ROOT / "docs/v4/cifry_vyvod.md"
OUT_CSV = ROOT / "docs/v4/cifry_vyvod.csv"
CONTROL_SHIFTS = (37, 53, 71)
LIMIT_SHOW = 3  # сколько пар показывать в отчёте
MAX_CANDIDATE_HITS = 3  # больше пар при таком допуске означает случайные совпадения


@dataclass
class Cell:
    value: float
    where: str  # файл:строка


@dataclass
class Hit:
    kind: str           # сумма / разность / доля
    formula: str        # например «1 234 + 56 = X»
    error: float        # отклонение от X в единицах последнего знака


@dataclass
class Result:
    report: str
    number: cs.Number
    hits: list[Hit] = field(default_factory=list)
    control: float = 0.0
    verdict: str = "не выведено"


def load_cells(root: Path, rels: list[str]) -> list[Cell]:
    """Ячейки (абсолютные значения) цитируемых файлов с адресом строки."""
    cells: list[Cell] = []
    for rel in rels:
        with (root / rel).open(encoding="utf-8", errors="replace") as fh:
            for ln, line in enumerate(fh, start=1):
                for m in cs.CSV_NUM.finditer(line):
                    v = cs.parse_num(m.group(0))
                    if v is not None and v != 0:
                        cells.append(Cell(abs(v), f"{rel}:{ln}"))
    cells.sort(key=lambda c: c.value)
    return cells


class Index:
    def __init__(self, cells: list[Cell]):
        self.cells = sorted(cells, key=lambda c: c.value)
        self.values = [c.value for c in self.cells]

    def between(self, lo: float, hi: float) -> list[int]:
        i = bisect.bisect_left(self.values, lo)
        out = []
        while i < len(self.values) and self.values[i] <= hi:
            out.append(i)
            i += 1
        return out


def search(index: Index, target: float, tol: float, percent: bool, decimals: int) -> list[Hit]:
    """Все пары ячеек, дающие target (сумма, разность, доля) в пределах tol."""
    hits: list[Hit] = []
    cells = index.cells
    n = len(cells)
    unit = tol * 2  # одна единица последнего знака в значении X
    # сумма и разность: для каждой a ищем b
    for i, ca in enumerate(cells):
        a = ca.value
        # a + b = target, b >= a, чтобы пара не повторялась
        for j in index.between(max(a, target - tol - a), target + tol - a):
            if j < i:
                continue
            if j == i and abs(a * 2 - target) > tol:
                continue
            err = abs(a + cells[j].value - target) / unit
            hits.append(Hit("сумма", f"{fmt(a)} + {fmt(cells[j].value)}", err))
            if len(hits) > 10000:
                return hits
        # a - b = target, a > b
        for j in index.between(a - target - tol, a - target + tol):
            if j >= i:
                continue
            err = abs(a - cells[j].value - target) / unit
            hits.append(Hit("разность", f"{fmt(a)} - {fmt(cells[j].value)}", err))
            if len(hits) > 10000:
                return hits
    # доля: a / b = target (для «%» цель уже в долях)
    ratio = target / 100 if percent else target
    rtol = tol / 100 if percent else tol
    for cb in cells:
        b = cb.value
        for j in index.between((ratio - rtol) * b, (ratio + rtol) * b):
            ca = cells[j]
            err = abs(ca.value / b - ratio) / (2 * rtol) if rtol else 0.0
            hits.append(Hit("доля", f"{fmt(ca.value)} / {fmt(b)}" + (" (в %)" if percent else ""), err))
            if len(hits) > 10000:
                return hits
    return hits


def fmt(v: float) -> str:
    return f"{v:.10g}"


def classify(n: cs.Number, index: Index) -> Result:
    res = Result(report="", number=n)
    scales = [n.scale] if n.scale == 1.0 else [n.scale, 1.0]
    best: list[Hit] = []
    for sc in scales:
        target = n.value * sc
        tol = 0.5 * 10 ** (-n.decimals) * sc
        hits = search(index, target, tol * 1.000001 + 1e-12, n.percent, n.decimals)
        if len(hits) > len(best):
            best = hits
    res.hits = sorted(best, key=lambda h: h.error)
    ctrl = []
    for shift in CONTROL_SHIFTS:
        ctrl_target = (n.value + shift * 10 ** (-n.decimals)) * n.scale
        tol = 0.5 * 10 ** (-n.decimals) * n.scale
        ctrl.append(len(search(index, ctrl_target, tol * 1.000001 + 1e-12, n.percent, n.decimals)))
    res.control = sum(ctrl) / len(ctrl)
    # Кандидат только при малом числе пар и отсутствии совпадений на контрольных сдвигах. Даже тогда это не вывод:
    # при нескольких тысячах ячеек случайная пара попадает в допуск часто, поэтому вывод делает человек по формуле.
    if 1 <= len(res.hits) <= MAX_CANDIDATE_HITS and res.control == 0:
        kinds = sorted({h.kind for h in res.hits})
        res.verdict = "кандидат, проверить вручную: " + " / ".join(kinds)
    return res


def run(root: Path = ROOT) -> list[Result]:
    # собственный вывод (docs/v4/cifry_vyvod.csv) не входит в корпус, иначе каждое число находит себя
    by_file = {k: v for k, v in cs.load_file_values(root).items() if k != "docs/v4/cifry_vyvod.csv"}
    results: list[Result] = []
    for f in sorted((root / "reports/v4").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        cited = cs.cited_files(text, by_file)
        strong = cs.Corpus([p for rel in cited for p in by_file[rel]])
        everything = None
        index = Index(load_cells(root, cited))
        for n in cs.extract_numbers(text):
            if cs.check_number(n, strong):
                continue
            if everything is None:
                everything = cs.Corpus([p for v in by_file.values() for p in v])
            if cs.check_number(n, everything):
                continue  # есть в другом CSV: это не «без источника», учтено как слабое
            r = classify(n, index)
            r.report = f.name
            results.append(r)
    return results


def write(results: list[Result], md: Path = OUT_MD, csv_path: Path = OUT_CSV) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["отчёт", "строка", "число", "ед", "вывод", "совпадений", "контроль", "пример пары", "контекст"])
        for r in results:
            ex = "; ".join(f"{h.formula} ({h.kind}, отклонение {h.error:.2f} ед.)" for h in r.hits[:LIMIT_SHOW])
            w.writerow([r.report, r.number.line, r.number.text, _unit(r.number), r.verdict,
                        len(r.hits), f"{r.control:.1f}", ex, r.number.context])
    yes = sum(1 for r in results if r.verdict.startswith("кандидат"))
    capped = sum(1 for r in results if len(r.hits) > 10000)
    lines = [
        "# Числа без источника: вывод из ячеек цитируемых CSV (Т-23)",
        "",
        "Статус: автоматическая проверка, ждёт аудита. Отчёты reports/v4 и docs/v4/cifry_sverka.md не менялись.",
        "",
        "Скрипт: tools/cifry_vyvod.py (тест tests/test_cifry_vyvod.py, make test). Таблица: docs/v4/cifry_vyvod.csv.",
        "",
        "Что проверено: может ли число быть суммой, разностью или долей (a/b, для «%» также a/b×100) двух ячеек тех CSV, "
        "на которые ссылается отчёт, с допуском в половину последнего знака числа в тексте. Округление ячейки уже учтено "
        "сверкой. Контроль: тот же поиск для числа, сдвинутого на 37, 53 и 71 единицу последнего знака.",
        "",
        "«Кандидат» означает только, что в ячейках есть одна-три пары с таким значением и контрольные сдвиги их не дают. "
        "Смысл пары не проверен. Пока человек не подтвердил формулу, число в отчёте не считается выведенным.",
        "",
        f"Итого: чисел без источника {len(results)}; кандидатов для ручной проверки {yes}; "
        f"не выведено {len(results) - yes}. Чисел, где пар больше 10 000 (поиск обрезан): {capped}.",
        "",
        "Число чисел (90) больше, чем в сверке Т-9 (77): отчёт ndsimport.md дописан после Т-9 (286 чисел против 202, "
        "без источника 19 против 6). В остальных отчётах набор тот же.",
        "",
        "Вывод по методу: при корпусе в тысячи ячеек пара, попадающая в допуск в одну-две единицы последнего знака, "
        "встречается почти всегда, поэтому автоматический поиск не отличает вывод от случайности. Поэтому число "
        "считается выведенным только тогда, когда человек пересчитал его по формуле отчёта. Здесь нет ни одного такого "
        "пересчёта.",
        "",
        "| Отчёт | Строка | Число | Ед. | Вывод | Совпадений / контроль | Пример пары (отклонение в ед. последнего знака) |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        ex = "; ".join(f"{h.formula} ({h.kind}, {h.error:.2f})" for h in r.hits[:LIMIT_SHOW]) or "нет"
        lines.append(f"| {r.report} | {r.number.line} | {r.number.text} | {_unit(r.number)} | {r.verdict} | "
                     f"{len(r.hits)} / {r.control:.1f} | {ex} |")
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _unit(n: cs.Number) -> str:
    return cs._unit(n)


def main() -> int:
    results = run()
    write(results)
    yes = sum(1 for r in results if r.verdict.startswith("кандидат"))
    print({"numbers": len(results), "candidates": yes, "not_derived": len(results) - yes})
    return 0


if __name__ == "__main__":
    sys.exit(main())
