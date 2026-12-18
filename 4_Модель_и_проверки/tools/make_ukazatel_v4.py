"""Перекрёстный указатель этапа 12 (Т-18): docs/v4/ukazatel.csv.

Для каждой находки Н4 из docs/v4/nahodki.md строка:
  находка -> статья НК -> тест -> сертификат -> раздел отчёта.

Источники связей (ничего не вписывается руками):
  - заголовок и строка «Норма:» в docs/v4/nahodki.md (статьи НК: только сегмент до упоминания другого кодекса);
  - тесты: файлы tests/*.py, где в комментарии или тексте назван номер находки («Н4.x-y»);
  - сертификат: docs/v4/sertifikaty_spisok.csv (колонки «находка», «файл сертификата», «статус»);
  - разделы отчётов: reports/v4/*.md, ближайший заголовок выше упоминания номера.

Запуск: python3 tools/make_ukazatel_v4.py
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAHODKI = ROOT / "docs/v4/nahodki.md"
SPISOK = ROOT / "docs/v4/sertifikaty_spisok.csv"
OUT = ROOT / "docs/v4/ukazatel.csv"
TESTS = sorted((ROOT / "tests").glob("*.py"))
CERT_TEST = "tests/test_sertifikaty.py (проверка сертификата)"
REPORTS = sorted((ROOT / "reports/v4").glob("*.md"))

CODE_CUT = re.compile(r"Соцкодекс|ОСМС|Закон|КоАП|Социальн")
ART = re.compile(r"ст\. (\d+)")


def read_findings():
    """Список (id, норма_строка) из заголовков «## Н4.x-y. ...» и строк «Норма:»."""
    out = []
    cur = None
    for line in NAHODKI.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## (Н4\S+?)\. ", line)
        if m:
            cur = [m.group(1), ""]
            out.append(cur)
        elif cur is not None and line.startswith("Норма:") and not cur[1]:
            cur[1] = line[len("Норма:"):].strip()
    return [(f, n) for f, n in out]


def nk_articles(norma):
    """Статьи НК из сегмента нормы до упоминания другого кодекса (без дублей, по порядку)."""
    head = CODE_CUT.split(norma, maxsplit=1)[0]
    seen = []
    for a in ART.findall(head):
        if a not in seen:
            seen.append(a)
    return seen


def id_pattern(fid):
    return re.compile(re.escape(fid) + r"(?![\d])")


def tests_for(fid):
    pat = id_pattern(fid)
    return [str(p.relative_to(ROOT)) for p in TESTS if pat.search(p.read_text(encoding="utf-8"))]


def reports_for(fid):
    pat = id_pattern(fid)
    res = []
    for p in REPORTS:
        heading = None
        found = None
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                heading = line.lstrip("#").strip()
            if pat.search(line):
                found = heading
                break
        if found is not None:
            res.append(f"{p.relative_to(ROOT)}: {found or '(без заголовка)'}")
    return res


def spisok_rows():
    with open(SPISOK, encoding="utf-8", newline="") as f:
        return {r["находка"]: r for r in csv.DictReader(f)}


def build():
    sp = spisok_rows()
    rows = []
    for fid, norma in read_findings():
        s = sp.get(fid)
        cert = s["файл сертификата"] if s else ""
        status = s["статус"] if s else "нет в реестре"
        tests = tests_for(fid)
        if cert and not status.startswith("не написан"):
            tests = tests + [CERT_TEST]
        rep = reports_for(fid)
        arts = nk_articles(norma)
        rows.append({
            "находка": fid,
            "статья_НК": "; ".join(arts) if arts else "нет в НК (см. норма_строкой)",
            "норма_строкой": norma,
            "тест": "; ".join(tests) if tests else "нет",
            "сертификат": cert,
            "статус_сертификата": status,
            "раздел_отчёта": " | ".join(rep) if rep else "нет",
        })
    return rows


def main():
    rows = build()
    fields = ["находка", "статья_НК", "норма_строкой", "тест", "сертификат", "статус_сертификата", "раздел_отчёта"]
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} строк")


if __name__ == "__main__":
    main()
