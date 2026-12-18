"""Реестр открытых вопросов к тексту НК (М-2): docs/v4/otkrytye_voprosy.csv.

Источники: docs/razvilki.md, docs/v2/razvilki.md, docs/v3/razvilki.md, docs/v4/razvilki.md (развилки толкования),
docs/v3/rus_kaz.md (настоящие расхождения рус/каз, статус «оформлено») и docs/v4/rus_kaz_polnaya.csv (классы «неоднозначность», «дефект» расхождения рус/каз, С-8/С-10).
Строка реестра: статья, пункт, рус, каз, вопрос, решение, статус, источник, акт.
Статус: «открыт» (решения нет), «решено по умолчанию» (оба варианта в коде, по умолчанию один),
«снято» (неясности нет), «оформлено» (уже есть находка или строка таблиц внешнего контрольного набора).
Запуск: python3 tools/otkrytye_voprosy.py
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "v4" / "otkrytye_voprosy.csv"
COLS = ["статья", "пункт", "рус", "каз", "вопрос", "решение", "статус", "источник", "акт"]

REF = re.compile(r"(?:ст\.|статьи|статья|статей|ст)\s*(\d+(?:-\d+)?)(?:\s*п\.\s*(\d+(?:-\d+)?))?")
ACT = re.compile(r"(Соцкодекс|СК\b|ОСМС|КоАП|постановлени)")
DECIDED = re.compile(r"в коде|принят|по умолчанию|отклонён|основной\)|Выбор по умолчанию", re.I)
# развилки этапа 12, по которым решения нет (оба варианта даны, выбор за владельцем): статус «открыт» вручную
OPEN_V4 = {"Р4.2в-1", "Р4.5-1"}
CLOSED = re.compile(r"СНЯТА|снята|закрыта|\(закр", re.I)


def split_refs(text: str):
    """Пары (акт, статья, пункт) из строки нормы; акт определяется по слову перед ссылкой."""
    found = []
    last_act = "НК"
    pos = 0
    for m in REF.finditer(text):
        before = text[pos:m.start()]
        a = ACT.findall(before[-40:])
        if a:
            w = a[-1]
            last_act = "Соцкодекс" if w.startswith(("Соц", "СК")) else "ОСМС" if "ОСМС" in w else "иное"
        pos = m.end()
        found.append((last_act, m.group(1), m.group(2) or ""))
    out = []
    for r in found:
        if r not in out:
            out.append(r)
    return out


def status_of(head: str, body: str):
    if CLOSED.search(head) or CLOSED.search(body[:200]):
        return "снято", "неясность снята или закрыта по аудиту (см. запись развилки)"
    if DECIDED.search(body):
        return "решено по умолчанию", "оба чтения в коде, по умолчанию выбран вариант с пометкой «в коде» или «принят»"
    return "открыт", ""


def razvilki_rows():
    rows = []
    for rel, sep in (("docs/razvilki.md", "## "), ("docs/v2/razvilki.md", "## "), ("docs/v4/razvilki.md", "## ")):
        text = (ROOT / rel).read_text(encoding="utf-8")
        parts = re.split(r"^## ", text, flags=re.M)[1:]
        for p in parts:
            head, _, body = p.partition("\n")
            m = re.match(r"(Р[\d.\-]+(?:[^\W\d_]+\d*-\d+)?)\.?\s*(.*)", head)
            if not m:
                continue
            rid, title = m.group(1).rstrip(".-"), m.group(2)
            norm = re.search(r"Норма[^\n]*", body)
            src = norm.group(0) if norm else head
            refs = split_refs(src) or split_refs(head)
            st, dec = status_of(head, body)
            if rid in OPEN_V4:
                st, dec = "открыт", ""
            for act, art, pt in refs or [("НК", "", "")]:
                rows.append([art, pt, "", "", f"{rid}: {title}", dec, st, f"{rel} {rid}", act])
    text = (ROOT / "docs/v3/razvilki.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        m = re.match(r"- (Р3\.\d+-\d+)\s*(.*)", line)
        if not m:
            continue
        rid, rest = m.group(1), m.group(2)
        par = re.match(r"\(([^)]*)\)|(СНЯТА[^.]*)", rest)
        head = par.group(0) if par else rest[:120]
        st, dec = status_of(head, rest)
        refs = split_refs(head)
        title = rest[:160]
        for act, art, pt in refs or [("НК", "", "")]:
            rows.append([art, pt, "", "", f"{rid}: {title}", dec, st, f"docs/v3/razvilki.md {rid}", act])
    return rows


# настоящие расхождения рус/каз из docs/v3/rus_kaz.md: (акт, статья, пункт, что, находка)
RUS_KAZ_MD = [
    ("НК", "537", "п. 6 пп. 1)", "ставки 2 805 и 2850, 187 и 180 различаются", "Н3.4-15, Р3.4-4"),
    ("Соцкодекс", "58", "п. 1", "комиссия ЕНПФ 0,008 % (рус) и 0,08 % (каз)", "Н3.4-16"),
    ("НК", "370", "пп. 15)", "ссылка 399 (рус) и 339 (каз)", "Н3.4-20"),
    ("НК", "579", "п. 3 ч. 2", "ссылка 577 (рус) и 578 (каз)", "Н3.4-18, Р3.4-6"),
    ("НК", "592", "п. 5 пп. 1)", "ссылка 9) (рус) и 19) (каз)", "Н3.4-18"),
    ("НК", "821", "", "ссылка 426 (рус) и 420 (каз)", "Н3.4-20"),
    ("НК", "778", "п. 1 пп. 2)", "в каз. нет «пункта 2» статьи 774", "Н3.4-22"),
    ("Соцкодекс", "40", "", "ссылка 256 (рус) и 255 (каз)", "Н3.4-20"),
    ("Соцкодекс", "245", "п. 3", "подпункт 4) (рус) и 1) (каз)", "Н3.4-20"),
]


def rus_kaz_md_rows():
    """Строки «оформлено» из docs/v3/rus_kaz.md; запись должна быть в файле (проверка по номеру находки)."""
    text = (ROOT / "docs/v3/rus_kaz.md").read_text(encoding="utf-8")
    rows = []
    for act, art, pt, what, nah in RUS_KAZ_MD:
        first = nah.split(",")[0].strip()
        if first not in text:
            continue
        rows.append([art, pt, "", "", what, f"находка {nah}: см. docs/v3/rus_kaz.md", "оформлено",
                     "docs/v3/rus_kaz.md", act])
    return rows


def rus_kaz_rows():
    rows = []
    with open(ROOT / "docs/v4/rus_kaz_polnaya.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            cls = r["класс"]
            if not cls.startswith(("неоднозначность", "дефект")):
                continue
            if cls.startswith("дефект") and "дубль" not in cls and "известно" not in cls and "Н3." not in cls:
                st, dec = "оформлено", "дефект расхождения рус/каз: находка Н3.9-RK или строка таблиц A/B (см. класс)"
            elif re.search(r"дубль|Н3\.|таблица|таблицы|уже в реестре|известно", cls):
                st, dec = "оформлено", "уже есть находка или строка таблиц внешнего контрольного набора: " + cls
            else:
                st, dec = "открыт", ""
            rows.append([r["статья"], r["пункт"] + (" " + r["подпункт"] if r["подпункт"] else ""),
                         r["рус дословно"][:300], r["каз дословно"][:300], r["что меняется"][:300],
                         dec, st, "docs/v4/rus_kaz_polnaya.csv", "НК"])
    return rows


def build():
    rows = razvilki_rows() + rus_kaz_md_rows() + rus_kaz_rows()
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    rows = build()
    from collections import Counter
    print(len(rows), Counter(r[6] for r in rows))
