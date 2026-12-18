"""Сборка docs/v4/web/data.json для страницы публикации 2 (Т-11).

Данные не считаются заново: каждая запись берётся из готового файла этапа 12 дословно
(строки CSV сохраняются как строки, числа не пересчитываются). Источник каждого блока указан полем «файл».

Запуск: python3 tools/make_web_data_v4.py            (записать docs/v4/web/data.json)
        python3 tools/make_web_data_v4.py --stdout   (вывести JSON без записи)
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "v4" / "web" / "data.json"

NAHODKI = "docs/v4/nahodki.md"
CSV_BLOCKS = [
    ("zerno_mery_itogo", "docs/v4/zerno/mery_itogo.csv", "Зерно: сводка мер (бюджет, хозяйство, переток), тенге"),
    ("zerno_nds_vozvrat", "docs/v4/zerno/nds_vozvrat_po_rezhimam.csv", "Зерно: возврат НДС по режимам участников, тенге на тонну"),
    ("impvat_otrasli", "docs/v4/impvat/otrasli.csv", "НДС при импорте: заморозка и цена денег по отраслям"),
    ("maslihaty_karta", "docs/v4/maslihaty_karta.csv", "Маслихаты: решения по областям и видам налога"),
]

HEADING = re.compile(r"^## (Н4\.[^ ]+?)\. (.+?)\s*$")
NORM = re.compile(r"^Норма: (.+)$")
TYPE = re.compile(r"^Тип: (.+)$")


def read_csv(path: Path) -> list[dict[str, str]]:
    # Значения остаются строками: цифры в CSV не пересчитываются и не округляются.
    with path.open(encoding="utf-8", newline="") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def parse_nahodki(path: Path) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    cur: dict[str, str] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = HEADING.match(line)
        if m:
            cur = {"id": m.group(1), "zagolovok": m.group(2), "norma": "", "tip": ""}
            items.append(cur)
            continue
        if line.startswith("## "):
            cur = None
            continue
        if cur is None:
            continue
        n = NORM.match(line)
        if n and not cur["norma"]:
            cur["norma"] = n.group(1)
            continue
        t = TYPE.match(line)
        if t and not cur["tip"]:
            cur["tip"] = t.group(1)
    return items


def build() -> dict:
    nahodki = parse_nahodki(ROOT / NAHODKI)
    data: dict = {
        "versiya": 1,
        "primechanie": "Собрано tools/make_web_data_v4.py из файлов репозитория; цифры не пересчитаны, строки дословные.",
        "blocks": {},
        "nahodki": {"file": NAHODKI, "count": len(nahodki), "items": nahodki},
    }
    for key, rel, title in CSV_BLOCKS:
        rows = read_csv(ROOT / rel)
        data["blocks"][key] = {"file": rel, "title": title, "count": len(rows), "rows": rows}
    return data


def main(argv: list[str]) -> int:
    text = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    if "--stdout" in argv:
        sys.stdout.write(text)
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"записано {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
