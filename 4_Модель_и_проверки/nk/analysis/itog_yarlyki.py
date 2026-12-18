"""Счёт ярлыков и принципов по docs/v3/nahodki.md для reports/v3/itog.md раздел 6 (А3-82 п. 5)."""
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# заголовок находки: Н3.9-87-1., Н3.9-RK460-1., Н3.9-A58. (суффикс и буквенный номер допустимы, А4-51 п. 1)
HEAD_RX = r"(?m)^## (?=Н3\.\d+-[A-Za-zА-Я]*\d+(?:-\d+)?\.)"
LABELS = ("нелогичное", "несправедливое", "неадекватное", "несоразмерное")


def blocks():
    t = (ROOT / "docs" / "v3" / "nahodki.md").read_text(encoding="utf-8")
    return re.split(HEAD_RX, t)[1:]


def count():
    """Как в reports/v3/itog.md: считаются все блоки реестра."""
    return _count(blocks())


def count_bez_dublej():
    """Без записей с пометкой «ДУБЛЬ» в заголовке (статья ред5: дубли в сводных подсчётах второй раз не считаются, решение
    владельца 11.12.2026)."""
    return _count([b for b in blocks() if "ДУБЛЬ" not in b.split("\n", 1)[0].upper()])


def _count(bl):
    lab, pr = Counter(), Counter()
    without = 0
    outside = 0      # есть строка «Ярлыки», но нет ни одного из четырёх ярлыков раздела «Критерии»
    outside27 = 0    # из них со ссылкой на ст. 27
    for b in bl:
        ms = re.findall(r"(?m)^Ярлык[^\n]*", b)
        if not ms:
            without += 1
            continue
        s = " ".join(ms)
        for k in LABELS:
            if k in s:
                lab[k] += 1
        if not any(k in s for k in LABELS):
            outside += 1
            if re.search(r"ст\. 27\b", s):
                outside27 += 1
        for k in set(re.findall(r"ст\. (2[5-9]|3[0-2])\b", s)):
            pr[k] += 1
    return {"blocks": len(bl), "without": without, "outside": outside, "outside27": outside27, "snyata": sum(1 for b in bl if re.search(r"СНЯТА|ДУБЛЬ", b.split("\n", 1)[0].upper())), "labels": dict(lab), "principles": dict(pr)}


if __name__ == "__main__":
    print(count())
