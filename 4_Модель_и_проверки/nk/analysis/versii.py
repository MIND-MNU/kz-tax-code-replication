"""Пункт 11.25 PLAN3.md: история редакций и сроки действия норм (НК ст. 848).
1) сравнение sources/versions/nk_2025-07-18_rus.txt и nk_2026-06-11_rus.txt по статьям (меняются только пометки ИЗПИ о законе № 308-VIII);
2) разбор ст. 848 п. 2: нормы, действующие до 1 января 2027-2031 годов; повторы одной нормы с разными датами."""
import re
import pathlib
import collections
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
VER = ROOT / "sources" / "versions"
SRC = ROOT / "sources" / "nk"


def articles(path):
    t = path.read_text(encoding="utf-8")
    d = {}
    for p in re.split(r"^(?=Статья \d+\.)", t, flags=re.M):
        m = re.match(r"Статья (\d+)\.", p)
        if m:
            d[int(m.group(1))] = p
    return d


def changed_articles():
    a = articles(VER / "nk_2025-07-18_rus.txt")
    b = articles(VER / "nk_2026-06-11_rus.txt")
    norm = lambda s: re.sub(r"\s+", " ", s).strip()
    return sorted(n for n in a if norm(a[n]) != norm(b.get(n, "")))


def notes_in_current():
    """Пометки ИЗПИ о будущих изменениях в sources/nk: статья, закон, дата ввода."""
    rows = []
    for p in sorted(SRC.glob("st_*.txt")):
        n = int(p.stem[3:])
        for m in re.finditer(r"([^\n]*Законом? РК от (\d\d\.\d\d\.\d{4}) № ([\w\-]+)[^\n]*)", p.read_text(encoding="utf-8")):
            d = re.search(r"вводится в действие с (\d\d\.\d\d\.\d{4})", m.group(1))
            rows.append(dict(статья=n, закон=m.group(2) + " № " + m.group(3), введение=d.group(1) if d else ""))
    return pd.DataFrame(rows)


def sunset():
    """Нормы, действующие до даты (ст. 848 п. 2): (дата, фрагмент, статья)."""
    t = (SRC / "st_0848.txt").read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^\d\) (.*?) действуют до 1 января (\d{4}) года", t, flags=re.M):
        body, year = m.group(1), int(m.group(2))
        pos = 0
        for mm in re.finditer(r"(?:статьи|статья|глава) (\d+)", body):
            frag = body[pos:mm.end()].strip(" ,")
            frag = re.sub(r"^и ", "", frag)
            out.append(dict(до=year, фрагмент=frag, статья=int(mm.group(1))))
            pos = mm.end()
    return pd.DataFrame(out)


def repeats():
    """Подпункт упомянут при двух разных датах окончания."""
    s = sunset()
    rows = []
    for _, r in s.iterrows():
        for sub in re.findall(r"(\d+)\)", r["фрагмент"]):
            rows.append((r["статья"], sub, r["до"], r["фрагмент"]))
    d = collections.defaultdict(set)
    for art, sub, y, frag in rows:
        if "части первой пункта 2" in frag or art != 337:
            d[(art, sub)].add(y)
    return {k: sorted(v) for k, v in d.items() if len(v) > 1}


if __name__ == "__main__":
    print(changed_articles())
    print(notes_in_current().groupby(["закон", "введение"]).size())
    s = sunset()
    s.to_csv(ROOT / "data" / "results" / "v3_sroki_deistviya.csv", index=False, encoding="utf-8")
    print(s.groupby("до").size(), repeats())
