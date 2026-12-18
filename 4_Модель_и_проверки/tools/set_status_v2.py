"""Проставление статусов в docs/v2/pokrytie.csv: set_status(статья, статус, где, пункт=None, подпункты=None, примечание='')."""
import csv
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "docs" / "v2" / "pokrytie.csv"


def set_status(article, status, where, point=None, sub=None, note=""):
    """sub: None (все), строка или набор подпунктов вида '1)'. Возвращает число изменённых строк."""
    with open(P, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields, rows = rd.fieldnames, list(rd)
    n = 0
    subs = {sub} if isinstance(sub, str) else (set(sub) if sub is not None else None)
    for r in rows:
        if str(r["статья"]) != str(article):
            continue
        if point is not None and str(r["пункт"]) != str(point):
            continue
        if subs is not None and r["подпункт"] not in subs:
            continue
        r["статус"], r["где"] = status, where
        if note:
            r["примечание"] = note
        n += 1
    with open(P, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return n


def set_link(article, mention, status, where, point=None, sub=None, file="svyazi.csv"):
    """Статус связи: по статье, подстроке упоминания, необязательно пункту и подпункту. Возвращает число строк."""
    p = P.parent / file
    with open(p, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields, rows = rd.fieldnames, list(rd)
    n = 0
    for r in rows:
        if str(r["статья"]) != str(article) or mention not in r["упоминание"]:
            continue
        if point is not None and str(r["пункт"]) != str(point):
            continue
        if sub is not None and r["подпункт"] != sub:
            continue
        r["статус"], r["где"] = status, where
        n += 1
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return n


def set_institute(concept_substr, status, where):
    p = P.parent / "instituty.csv"
    with open(p, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields, rows = rd.fieldnames, list(rd)
    n = 0
    for r in rows:
        if concept_substr in r["понятие"]:
            r["статус"], r["где"] = status, where
            n += 1
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return n


def close_chapter(name):
    with open(P.parent / "pokrytie_gotovo.txt", "a", encoding="utf-8") as f:
        f.write(name + "\n")
