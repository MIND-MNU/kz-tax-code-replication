"""Г4-55 п. 1 PLAN4.md: цитаты закона, расходящиеся с sources/ только в ё, тире и пробелах, приводятся к дословному тексту.

Берутся строки docs/v3/citaty_razmetka.csv с результатом «дословно с точностью до ё и тире» (нечётная половина П-1);
для каждой части фрагмента (между «...») находится вхождение в указанном файле sources/ и фрагмент в отчёте заменяется
на дословный кусок. Фрагменты короче трёх слов не правятся (ярлыки). Правки дописываются в docs/v3/citaty_pravki.csv.
Запуск: python3 tools/citaty_g455.py [--dry]
"""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_R = os.path.join(ROOT, "docs", "v3", "citaty_razmetka.csv")
CSV_P = os.path.join(ROOT, "docs", "v3", "citaty_pravki.csv")


def norm_map(text):
    """Возвращает (нормализованная строка, список индексов в исходном тексте)."""
    out, idx = [], []
    prev_space = False
    for i, ch in enumerate(text):
        if ch.isspace():
            if prev_space:
                continue
            out.append(" ")
            idx.append(i)
            prev_space = True
            continue
        prev_space = False
        c = ch.lower()
        if c == "ё":
            c = "е"
        if c in "–—−":
            c = "-"
        out.append(c)
        idx.append(i)
    return "".join(out), idx


def nf(s):
    return norm_map(s)[0].strip(" ,;:.")


def verbatim(part, src_text, cache={}):
    key = id(src_text)
    if key not in cache:
        cache[key] = norm_map(src_text)
    n, idx = cache[key]
    p = nf(part)
    j = n.find(p)
    if j < 0 or n.find(p, j + 1) >= 0 and False:
        return None
    a, b = idx[j], idx[j + len(p) - 1] + 1
    return src_text[a:b]


def main(dry=False):
    rows = list(csv.reader(open(CSV_R, encoding="utf8")))[1:]
    changes = []
    for r in rows:
        if r[5] != "дословно с точностью до ё и тире":
            continue
        rep, frag, src = r[1], r[3], r[6]
        if len(frag.split()) < 3 or not src or not os.path.exists(os.path.join(ROOT, src)):
            continue
        rt = open(os.path.join(ROOT, rep), encoding="utf8").read()
        st = open(os.path.join(ROOT, src), encoding="utf8", errors="replace").read()
        for part in [p.strip() for p in re.split(r"…|\.\.\.", frag)]:
            part = part.strip(" ,;:")
            if len(part.split()) < 2:
                continue
            v = verbatim(part, st)
            if v is None:
                continue
            v = re.sub(r"\s+", " ", v)
            if v == part or v.lower() == part.lower():
                continue
            if rt.count(part) != 1:
                # несколько вхождений: берётся ближайшее к строке из таблицы
                lines = [i + 1 for i, l in enumerate(rt.split("\n")) if part in l]
                want = int(r[2])
                best = min(lines, key=lambda x: abs(x - want))
                print("несколько вхождений", rep, part[:40], lines, "выбрана", best, "строка таблицы", want)
                changes.append((rep, part, v, src, best))
                continue
            changes.append((rep, part, v, src, None))
    for c in changes:
        print(c[0], "|", c[1][:70], "=>", c[2][:70])
    print(len(changes))
    if dry:
        return
    new = []
    for rep, part, v, src, ln in changes:
        p = os.path.join(ROOT, rep)
        t = open(p, encoding="utf8").read()
        if ln is not None:
            ls = t.split("\n")
            ls[ln - 1] = ls[ln - 1].replace(part, v)
            open(p, "w", encoding="utf8").write("\n".join(ls))
            new.append([rep, ln, part, v, "", src + " (Г4-55 п. 1: ё, тире, пробелы)"])
        elif t.count(part) == 1:
            open(p, "w", encoding="utf8").write(t.replace(part, v))
            new.append([rep, "", part, v, "", src + " (Г4-55 п. 1: ё, тире, пробелы)"])
    if new:
        with open(CSV_P, "a", encoding="utf8", newline="") as f:
            csv.writer(f).writerows(new)


if __name__ == "__main__":
    main("--dry" in sys.argv)
