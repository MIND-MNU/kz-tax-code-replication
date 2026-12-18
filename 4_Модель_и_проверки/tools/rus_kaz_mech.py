"""Механическая сверка текстов НК на русском и государственном языках по пунктам (С-8б).

Не решает, есть ли дефект: показывает места, которые исполнитель обязан прочитать и разобрать.
Сравнивает по каждому пункту и подпункту:
  - число пунктов статьи и подпунктов пункта;
  - числа в тексте (суммы, проценты, МРП, сроки в днях), без номеров статей;
  - номера статей, на которые ссылается текст;
  - слова-маркеры границ и объёма («не позднее», «не ранее», «включительно», «полностью», «в части», «за исключением»).

Запуск: python3 tools/rus_kaz_mech.py 53 55 95      (номера статей)
        python3 tools/rus_kaz_mech.py 1-848 --csv docs/v4/rus_kaz_mech.csv
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RU_DIR = ROOT / "sources" / "nk"
KK_FILE = ROOT / "sources" / "nk2025_kaz.txt"

PUNKT = re.compile(r"^(\d+(?:-\d+)?)\.\s")
PODP = re.compile(r"^(\d+(?:-\d+)?)\)\s")
# ссылки на статьи: «статьи 679», «статьями 55 и 58», «679-бабы», «55 және 58-баптар»
RU_REF = re.compile(r"стат(?:ья|ьи|ье|ью|ьей|ей|ьям|ьями|ьях)\s+((?:\d+(?:-\d+)?(?:\s*(?:,|и|–|-)\s*)?)+)")
KK_REF = re.compile(r"((?:\d+(?:-\d+)?(?:\s*(?:,|және|–|-)\s*)?)+)-?\s*(?:бап|баб)")
NUM = re.compile(r"\d+(?:[.,]\d+)?")

MARKERS = [
    ("не позднее", "кешіктірмей"),
    ("не ранее", "ерте емес"),
    ("включительно", "қоса алғанда"),
    ("полностью", "толық"),
    ("в части", "бөлігінде"),
    ("за исключением", "қоспағанда"),
    ("не более", "аспайтын"),
    ("не менее", "кем емес"),
    ("по день", "күнді қоса"),
]


def ru_article(n: int) -> list[str]:
    f = RU_DIR / f"st_{n:04d}.txt"
    if not f.exists():
        return []
    return [l.rstrip("\n") for l in f.read_text(encoding="utf-8").splitlines()]


_KK_CACHE: dict[int, list[str]] | None = None


def kk_articles() -> dict[int, list[str]]:
    global _KK_CACHE
    if _KK_CACHE is None:
        out: dict[int, list[str]] = {}
        cur = None
        head = re.compile(r"^(\d+)-бап\.")
        for line in KK_FILE.read_text(encoding="utf-8").splitlines():
            m = head.match(line.strip())
            if m:
                cur = int(m.group(1))
                if cur in out:  # повтор заголовка (оглавление) — берём последний полный текст
                    out[cur] = []
                out[cur] = [line]
                continue
            if cur is not None:
                out[cur].append(line)
        _KK_CACHE = out
    return _KK_CACHE


def split(lines: list[str]) -> dict[str, str]:
    """Ключ «п» или «п.пп» → текст пункта/подпункта (с последующими абзацами)."""
    parts: dict[str, list[str]] = {"0": []}
    p, key = "0", "0"
    for line in lines[1:]:
        s = line.strip()
        if not s:
            continue
        m = PUNKT.match(s)
        if m:
            p = m.group(1)
            key = p
            parts.setdefault(key, []).append(s)
            continue
        m = PODP.match(s)
        if m:
            key = f"{p}.{m.group(1)}"
            parts.setdefault(key, []).append(s)
            continue
        parts.setdefault(key, []).append(s)
    return {k: " ".join(v) for k, v in parts.items() if v}


def refs(text: str, rx: re.Pattern) -> set[str]:
    out: set[str] = set()
    for m in rx.finditer(text):
        out |= set(re.findall(r"\d+(?:-\d+)?", m.group(1)))
    return out


def numbers(text: str, rf: set[str]) -> list[str]:
    # убрать номера подпунктов/пунктов в начале и ссылки на статьи/пункты
    t = re.sub(r"^\d+(?:-\d+)?[.)]\s", "", text)
    t = re.sub(r"\d+(?:-\d+)?\)\s*(?:подпункт|тармақша)", "", t)
    nums = [n.replace(",", ".") for n in NUM.findall(t)]
    return sorted(n for n in nums if n not in rf)


def compare(n: int) -> list[dict]:
    ru, kk = ru_article(n), kk_articles().get(n, [])
    rows: list[dict] = []
    if not ru or not kk:
        rows.append({"статья": n, "пункт": "", "вид": "нет текста", "рус": str(bool(ru)), "каз": str(bool(kk))})
        return rows
    R, K = split(ru), split(kk)
    rp = sorted(k for k in R if "." not in k and k != "0")
    kp = sorted(k for k in K if "." not in k and k != "0")
    if rp != kp:
        rows.append({"статья": n, "пункт": "", "вид": "состав пунктов", "рус": " ".join(rp), "каз": " ".join(kp)})
    for key in sorted(set(R) | set(K), key=lambda x: [int(re.sub(r"\D", "", y) or 0) for y in x.split(".")]):
        r, k = R.get(key, ""), K.get(key, "")
        if not r or not k:
            rows.append({"статья": n, "пункт": key, "вид": "нет в одном тексте", "рус": r[:120], "каз": k[:120]})
            continue
        rr, kr = refs(r, RU_REF), refs(k, KK_REF)
        if rr != kr:
            rows.append({"статья": n, "пункт": key, "вид": "ссылки на статьи", "рус": " ".join(sorted(rr)), "каз": " ".join(sorted(kr))})
        rn, kn = numbers(r, rr | kr), numbers(k, rr | kr)
        if rn != kn:
            rows.append({"статья": n, "пункт": key, "вид": "числа", "рус": " ".join(rn), "каз": " ".join(kn)})
        for ru_m, kk_m in MARKERS:
            a, b = ru_m in r.lower(), kk_m in k.lower()
            if a != b:
                rows.append({"статья": n, "пункт": key, "вид": f"маркер «{ru_m}»/«{kk_m}»", "рус": str(a), "каз": str(b)})
    return rows


def parse_args(argv: list[str]) -> tuple[list[int], str | None]:
    arts: list[int] = []
    out = None
    it = iter(argv)
    for a in it:
        if a == "--csv":
            out = next(it)
        elif "-" in a:
            x, y = a.split("-")
            arts += list(range(int(x), int(y) + 1))
        else:
            arts.append(int(a))
    return arts, out


def main(argv: list[str]) -> None:
    arts, out = parse_args(argv)
    rows = [r for n in arts for r in compare(n)]
    cols = ["статья", "пункт", "вид", "рус", "каз"]
    if out:
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        print(f"{len(rows)} строк в {out}")
    else:
        for r in rows:
            print(" | ".join(str(r.get(c, "")) for c in cols))


if __name__ == "__main__":
    main(sys.argv[1:])
