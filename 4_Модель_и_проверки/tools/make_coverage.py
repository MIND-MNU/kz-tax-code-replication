"""Реестр полного покрытия первой волны: каждая статья, пункт и подпункт из docs/scope.md.

Создаёт docs/pokrytie.csv, если его нет; при повторном запуске добавляет только новые строки и не трогает
уже проставленные статусы. Статусы: код (норма закодирована: в «где» модуль и тест), определение (понятие,
используется в «где»), процедура (не расчётная норма: сроки, формы, администрирование), отсылка (только
отсылает к другой норме, указать куда), вне модели (расчётная, но не моделируется: почему).
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WAVE = 2 if "--wave" in sys.argv and sys.argv[sys.argv.index("--wave") + 1] == "2" else 1
DOCS = ROOT / "docs" / ("v2" if WAVE == 2 else "")
OUT = DOCS / "pokrytie.csv"
FIELDS = ["глава", "статья", "пункт", "подпункт", "начало текста", "статус", "где", "примечание"]
ROW = re.compile(r"^\| (\d+(?:-\d+)?) \| .* \| (sources/\S+) \|$")
CHAP = re.compile(r"^## ((?:Глава|Раздел) [\d-]+)\.")
PUNKT = re.compile(r"^(\d+(?:-\d+)?)\.\s+\S")
PODP = re.compile(r"^(\d+(?:-\d+)?)\)\s*\S")


def rows_for(chapter: str, art: str, path: Path):
    lines = [l.strip() for l in path.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
    lines = [l for l in lines if not l.startswith(("Сноска.", "Примечание ИЗПИ", "Вниманию пользователей"))]
    punkt, out = "", []
    for l in lines:
        m = PUNKT.match(l)
        if m:
            punkt = m.group(1)
            out.append((chapter, art, punkt, "", l[:90]))
            continue
        m = PODP.match(l)
        if m:
            out.append((chapter, art, punkt, m.group(1) + ")", l[:90]))
    if not out:
        out.append((chapter, art, "", "", (lines[0] if lines else "")[:90]))
    return out


# Дополнительные акты (не НК): (название главы, файл, номер статьи). Номера статей могут совпадать с НК.
EXTRA = [("Соц. кодекс", f"sources/social/st_{n}.txt", n.lstrip("0")) for n in
         ("0243", "0244", "0245", "0246", "0248", "0249", "0250", "0251", "101_1", "102_1")] + \
        [("ОСМС", f"sources/osms/st_{n}.txt", n.lstrip("0")) for n in ("0005", "0014", "0027", "0028", "0029", "0031")]


def main() -> None:
    chapter, want = "", []
    for l in (DOCS / "scope.md").read_text(encoding="utf-8").splitlines():
        c = CHAP.match(l)
        if c:
            chapter = c.group(1)
        r = ROW.match(l)
        if r:
            want += rows_for(chapter, r.group(1), ROOT / r.group(2))
    for ch, f, art in (EXTRA if WAVE == 1 else []):
        want += rows_for(ch, art.replace("_", "-"), ROOT / f)
    have = {}
    if OUT.exists():
        with open(OUT, encoding="utf-8", newline="") as f:
            for d in csv.DictReader(f):
                have.setdefault((d["глава"], d["статья"], d["пункт"], d["подпункт"]), []).append(d)
    rows = []
    for ch, art, p, pp, txt in want:
        lst = have.get((ch, art, p, pp))
        d = lst.pop(0) if lst else {"статус": "", "где": "", "примечание": ""}
        rows.append({"глава": ch, "статья": art, "пункт": p, "подпункт": pp, "начало текста": txt,
                     "статус": d["статус"], "где": d["где"], "примечание": d["примечание"]})
    rows += [x for lst in have.values() for x in lst]        # строки, добавленные вручную (Социальный кодекс, ОСМС), сохраняются
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    empty = sum(1 for r in rows if not r["статус"])
    print(f"{OUT.relative_to(ROOT)}: строк {len(rows)}, без статуса {empty}", file=sys.stderr)


if __name__ == "__main__":
    main()
