"""Б3-50 п. 2: казахские фрагменты для 70 мест класса «не ранее» (docs/v3/ne_ranee.csv).
Для каждого места: пункт русского текста, порядковый номер вхождения «не ранее» (по фрагменту CSV), в казахском пункте то же по порядку
вхождение слов «кейін» / «ерте емес» / иного. Результат: docs/v3/ne_ranee_kaz.csv (акт, статья, пункт, номер вхождения, слово, строка файла, фрагмент дословно)."""
import csv, re
from pathlib import Path
from nk.analysis import rus_kaz as R

ROOT = Path(__file__).resolve().parents[2]

MARK = re.compile(r"(?<![а-яәіңғүұқөһ])(?:кейін|ерте емес|ерте)(?![а-яәіңғүұқөһ])", re.I)


def para(t, n):
    m = re.search(r"(?m)^%s\.\s" % n, t)
    m2 = re.search(r"(?m)^%d\.\s" % (int(n) + 1), t[m.end():])
    return m.start(), t[m.start(): m.end() + (m2.start() if m2 else len(t) - m.end())]


# вручную по тексту (в абзаце несколько слов «кейін» или нет ни одного): номер нужного вхождения; слово «бұрын» для НК ст. 181 п. 6
OVERRIDE = {("НК", "716", "7"): 1, ("СК", "91", "2"): 1}
SPECIAL = {("НК", "181", "6"): re.compile(r"кемінде он жұмыс күні бұрын")}


def build(rows=None):
    if rows is None:
        rows = list(csv.DictReader(open(ROOT / "docs/v3/ne_ranee.csv", encoding="utf-8")))
    rows = [dict(r) for r in rows]
    src = {"НК": ("nk2025_rus.txt", "nk2025_kaz.txt"), "СК": ("social_rus.txt", "social_kaz.txt")}
    cache, out = {}, []
    for r in rows:
        a, k, p = r["акт"], r["статья"], r["пункт"]
        if a not in cache:
            cache[a] = (R.split_articles(R.SRC / src[a][0], False), R.split_articles(R.SRC / src[a][1], True),
                        (R.SRC / src[a][1]).read_text(encoding="utf-8"))
        ru, kz, kzfull = cache[a]
        _, pr = para(ru[k], p)
        off, pk = para(kz[k], p)
        base = kzfull.index(kz[k]) + off
        frag = r["рус"].strip()
        pos = pr.find(frag[:60])
        n = len(re.findall("не ранее", pr[:pos + frag.find("не ранее")]))
        n = OVERRIDE.get((a, k, p), n)
        if (a, k, p) in SPECIAL:
            m = SPECIAL[(a, k, p)].search(pk)
            word, ms, me = "бұрын", m.start(), m.end()
        else:
            m = list(MARK.finditer(pk))[n]
            word, ms, me = m.group(0).lower(), m.start(), m.end()
        a0, a1 = base + ms, base + me
        ls = kzfull.rfind("\n", 0, a0) + 1
        le = kzfull.find("\n", a1)
        f0, f1 = max(ls, a0 - 70), min(le, a1 + 50)
        out.append((a, k, p, n, word, kzfull.count("\n", 0, a0) + 1, kzfull[f0:f1], r["класс"]))
    return out


def main(rows=None):
    o = build(rows)
    with open(ROOT / "docs/v3/ne_ranee_kaz.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["акт", "статья", "пункт", "номер_вхождения", "слово", "строка_файла", "фрагмент_каз", "класс_ранее"])
        w.writerows(o)
    from collections import Counter
    return Counter(x[4] for x in o), len(o)


if __name__ == "__main__":
    print(main())
