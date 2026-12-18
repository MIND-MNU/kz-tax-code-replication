"""Механическая проверка docs/v4/nahodki.md (Т-14 PLAN4.md).

Проверяет только то, что можно проверить без чтения смысла:
1) номер находки (заголовок «## Н4.x-y.») уникален;
2) в строке «Норма:» каждая статья (НК по умолчанию; «Соцкодекс» и «ОСМС» переключают акт)
   существует в sources; пункт «п. N» и подпункт «пп. k)» существуют в статье.
   Диапазон «ст. a-b», которого нет в sources как отдельной статьи, проверяется по каждой статье диапазона;
3) у находки есть сертификат: строка в docs/v4/sertifikaty_spisok.csv и существующий файл.
   Тестов по находкам в тексте нет, поэтому ссылка только на сертификат.

Тексты находок не меняются. Отчёт: docs/v4/nahodki_mehproverka.md.
Запуск: python3 tools/check_nahodki_v4.py
"""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from check_razbor import build_index, check_point  # noqa: E402

NAHODKI_PATH = os.path.join(ROOT, "docs", "v4", "nahodki.md")
SERT_PATH = os.path.join(ROOT, "docs", "v4", "sertifikaty_spisok.csv")
REPORT_PATH = os.path.join(ROOT, "docs", "v4", "nahodki_mehproverka.md")

HEAD_RE = re.compile(r"^## (Н4\.[\w.]+?-\d+)\. ")
ACT_RE = re.compile(r"(Соцкодекс[а-яё]*|ОСМС|НК 2017|НК)")
ST_RE = re.compile(r"ст\. ?(\d+(?:-\d+)?)((?:, \d+(?:-\d+)?(?![\d)]))*)")
ACT_MAP = {"НК": "nk", "ОСМС": "osms"}


def act_code(word):
    if word.startswith("Соцкодекс"):
        return "sk"
    if word == "НК 2017":
        return "nk2017"
    return ACT_MAP.get(word, "nk")


def read_findings(path=NAHODKI_PATH):
    """Список (id, норма-строка) по заголовкам «## Н4.…»; повторы id сохраняются."""
    out = []
    cur_id, norma = None, None
    with open(path, encoding="utf8") as f:
        for line in f:
            line = line.rstrip("\n")
            m = HEAD_RE.match(line)
            if m:
                if cur_id is not None:
                    out.append((cur_id, norma))
                cur_id, norma = m.group(1), None
                continue
            if line.startswith("## "):
                if cur_id is not None:
                    out.append((cur_id, norma))
                cur_id, norma = None, None
                continue
            if cur_id is not None and norma is None and line.startswith("Норма:"):
                norma = line[len("Норма:"):].strip()
    if cur_id is not None:
        out.append((cur_id, norma))
    return out


def parse_norma(norma):
    """Разбор строки «Норма:» на (акт, статья, [пункты], [подпункты]) по сегментам «ст. N»."""
    refs = []
    if not norma:
        return refs
    # позиции маркеров актов и статей
    marks = []
    for m in ACT_RE.finditer(norma):
        marks.append((m.start(), "act", act_code(m.group(1))))
    for m in ST_RE.finditer(norma):
        nums = [m.group(1)] + re.findall(r"\d+(?:-\d+)?", m.group(2) or "")
        marks.append((m.start(), "st", (nums, m.end())))
    st_marks = [(pos, val) for pos, kind, val in marks if kind == "st"]
    act = "nk"
    prev_end = 0
    for i, (pos, (nums, end)) in enumerate(st_marks):
        # акт задаётся словом перед «ст.», если между ним и статьёй нет скобок:
        # «Соцкодекс ст. 249», «закон об ОСМС ст. 28»; в скобках («…ОСМС)») акт не меняется
        gap = norma[prev_end:pos]
        am = list(ACT_RE.finditer(gap))
        if am and ")" not in gap[am[-1].end():] and "(" not in gap[am[-1].end():]:
            act = act_code(am[-1].group(1))
        prev_end = end
        # сегмент до следующей статьи
        nxt = st_marks[i + 1][0] if i + 1 < len(st_marks) else len(norma)
        seg = norma[end:nxt]
        points = [int(x) for x in re.findall(r"(?<!п)п\. ?(\d+)", seg)]
        subs = []
        for block in re.findall(r"пп\. ?([\d)\-–, ]+)", seg):
            for a, b in re.findall(r"(\d+)\)(?:\s*[-–]\s*(\d+)\))?", block):
                a = int(a)
                b = int(b) if b else a
                subs.extend(range(a, b + 1))
        for n in nums:
            refs.append((act, n, points, subs))
    return refs


def check_ref(index, act, article, points, subs):
    """Возвращает список проблем по одной ссылке; пустой список значит всё найдено."""
    if act == "nk2017":
        return ["редакция НК 2017 года: текста в sources нет, не проверено"]
    arts = index.get(act, {})
    if "-" in article and article not in arts:
        a, b = (int(x) for x in article.split("-"))
        if b - a > 60:
            return [f"диапазон статей {article} слишком широк для проверки"]
        problems = []
        for n in range(a, b + 1):
            if str(n) not in arts:
                problems.append(f"статьи {n} нет в sources ({act})")
        return problems
    if article not in arts:
        return [f"статьи {article} нет в sources ({act})"]
    text = arts[article]
    problems = []
    for p in points or [None]:
        problems += check_point(text, p, subs if p is None else [])
    if points and subs:
        # подпункты проверяются в тексте статьи целиком
        problems += [x for x in check_point(text, None, subs) if x not in problems]
    return problems


def read_certs(path=SERT_PATH):
    with open(path, encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    return {r["находка"]: r for r in rows}


def run():
    index = build_index()
    findings = read_findings()
    certs = read_certs()
    ids = [i for i, _ in findings]
    dups = sorted({i for i in ids if ids.count(i) > 1})
    results = []
    for fid, norma in findings:
        problems = []
        refs = parse_norma(norma)
        if norma is None:
            problems.append("нет строки «Норма:»")
        elif not refs:
            problems.append("в строке «Норма:» не найдено ни одной статьи")
        for act, article, points, subs in refs:
            for p in check_ref(index, act, article, points, subs):
                problems.append(f"{act} ст. {article}: {p}")
        cert = certs.get(fid)
        if cert is None:
            problems.append("нет строки в docs/v4/sertifikaty_spisok.csv")
            cert_status = "нет"
        else:
            path = os.path.join(ROOT, cert["файл сертификата"])
            if os.path.exists(path):
                cert_status = cert["файл сертификата"]
            else:
                problems.append(f"файл сертификата не найден: {cert['файл сертификата']}")
                cert_status = "нет файла"
        results.append((fid, len(refs), problems, cert_status, norma or ""))
    write_report(results, dups)
    bad = sum(1 for r in results if r[2])
    print(f"находок: {len(results)}, с замечаниями: {bad}, повторов номеров: {len(dups)}")
    return results, dups


NOTES = {
    "Н4.T9-1": "сертификат lean/Certificates/nahodki/N4_T9_1.lean не написан (статус в docs/v4/sertifikaty_spisok.csv: «не написан»); "
               "это разрыв для Т-5б2, в этом пункте не исправлялся.",
    "Н4.T4-1": "норма из Methodology Handbook B-READY (vendor/v4), в «Норма» нет статьи НК; сертификат не написан (статус «не написан»). "
               "Это разрыв по требованию «у каждой находки есть статья»; текст находки не менялся.",
    "Н4.T10-1": "в sources/nk/st_0726.txt абзацы статьи не пронумерованы (первый абзац без «1.»), поэтому «п. 1» механически не находится; "
                "ссылки «НК 2017» проверяются не по тексту (текста старой редакции в sources нет).",
}


def write_report(results, dups, path=REPORT_PATH):
    lines = [
        "# Механическая проверка находок этапа 12 (Т-14)",
        "",
        "Скрипт: tools/check_nahodki_v4.py. Проверено: номер уникален; каждая статья, пункт и подпункт",
        "из строки «Норма:» есть в sources; есть сертификат (docs/v4/sertifikaty_spisok.csv, файл существует).",
        "Тесты по находкам в тексте не указаны, поэтому ссылка только на сертификат.",
        "Смысл нормы и текст находок не проверялись и не менялись.",
        "",
        f"Находок: {len(results)}. С замечаниями: {sum(1 for r in results if r[2])}. Повторов номера: {len(dups)}"
        + (f" ({', '.join(dups)})" if dups else "") + ".",
        "",
        "| Находка | Ссылок | Сертификат | Замечания |",
        "|---|---|---|---|",
    ]
    for fid, nrefs, problems, cert, _ in results:
        note = "; ".join(problems) if problems else "нет"
        lines.append(f"| {fid} | {nrefs} | {cert} | {note} |")
    lines.append("")
    flagged = [(fid, problems) for fid, _, problems, _, _ in results if problems]
    if flagged:
        lines += ["## Оговорки по замечаниям", ""]
        for fid, _ in flagged:
            if fid in NOTES:
                lines.append(f"- {fid}: {NOTES[fid]}")
        lines.append("")
    with open(path, "w", encoding="utf8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    run()
