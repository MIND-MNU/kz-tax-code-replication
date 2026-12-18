"""Пункт 11.40, вид «неопределённый термин»: устойчивые обороты «прилагательное + существительное», которые много раз
применяются в тексте НК, Соцкодекса и закона об ОСМС, но ни разу не определены ни в одной статье-словаре.
Метод (приближённый, без морфологии): 1) определения: строки «N) термин – ...» в статьях НК 3-6, 8-11, 18-19, 21, 304, 332 и
в ст. 1 Соцкодекса и ОСМС; 2) кандидаты: пары слов (первое слово оканчивается на -ый/-ой/-ий/-ая/-ое/-ые/-ых/-ого/-ом и т. п.,
второе из списка ключевых существительных), встречающиеся в 6 и более статьях; 3) оборот считается определённым, если его первые
5 букв первого слова и первые 5 букв второго слова стоят рядом в какой-либо строке определения; 4) вывод: частота, число статей,
в скольких из них в абзаце есть слова о сумме. Результат docs/v3/opredelennost_terminy.csv. Это перечень для разбора юристом, не вывод о дефекте."""
import re, csv, pathlib
from collections import defaultdict
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = [("НК", ROOT / "sources" / "nk"), ("СК", ROOT / "sources" / "social"), ("ОСМС", ROOT / "sources" / "osms")]
NK_DEF = {3, 4, 5, 6, 8, 9, 10, 11, 18, 19, 21, 304, 332}
NOUNS = ("доход|деятельност|лиц|организац|имуществ|услуг|объект|сумм|расход|обязательств|плательщик|сделк|взнос|период|"
         "работ|товар|участ|средств|договор|вычет|выплат|отчислен|платеж|предприниматель|контракт|стоимост|ставк|налог").split("|")
ADJ = r"[а-яё]{4,}(?:ый|ой|ий|ая|ое|ые|ых|ого|ому|ом|ую|ими|ыми|ей|ей)"
SUM = r"ставк|размер|сумм|налогооблагаем|база|базы|исчисл|\d+\s*(?:процент|%)|МРП|МЗП"


def stem(w, n=5):
    return w.lower()[:n]


def articles():
    for doc, folder in DOCS:
        for p in sorted(folder.glob("st_*.txt")):
            m = re.match(r"st_(\d+)(?:_(\d+))?", p.stem)
            if not m:
                continue
            art = int(m.group(1))
            yield doc, art, p.read_text(encoding="utf-8")


LOC = []


def definitions():
    del LOC[:]
    defs = []
    for doc, art, text in articles():
        if (doc == "НК" and art in NK_DEF) or (doc != "НК" and art == 1):
            for ln in text.split("\n")[1:]:
                m = re.match(r"\d+\)\s+(.{3,160}?)\s+[–-]\s", ln)
                if m:
                    defs.append(m.group(1).lower()); LOC.append(f"{doc} ст. {art}")
    return defs


def definitions_text():
    """(LOC дополняется той же длины, что и список)."""
    """Строки, где оборот стоит в начале и сразу определяется: «X – ...», «X признаётся ...», «под X понимается ...» (в любой статье)."""
    out = []
    for doc, art, text in articles():
        for ln in text.split("\n")[1:]:
            l = re.sub(r"^\s*(\d+(-\d+)?[.)]\s*)+", "", ln).replace('"', "").strip().lower()
            m = re.match(r"(.{3,70}?)\s+(–|-|признает|признаю|понимает|является|считает|определяет)", l)
            if m:
                out.append(m.group(1)); LOC.append(f"{doc} ст. {art}")
            m = re.search(r"под\s+(.{3,60}?)\s+понима", l)
            if m:
                out.append(m.group(1)); LOC.append(f"{doc} ст. {art}")
            m = re.match(r"(.{3,60}?)\s+(?:период|стоимост|доход|налог|сумм|лиц)\w*\s+(признает|признаю)", l)
    return out


def find_def(adj, sn, defw, defs):
    """Строка определения, где основа первого слова и основа второго стоят рядом (второе через 0-1 слово после первого).
    Основа первого слова: 5 букв, для «средн...» 8 букв (среднемесячный и среднедушевой разные)."""
    n = 8 if adj.startswith("средн") else 5
    for ws, d, loc in zip(defw, defs, LOC):
        for i, w in enumerate(ws):
            if w[:n] == adj[:n] and any(x.startswith(sn) for x in ws[i + 1:i + 3]):
                return f"{loc}: {d}"
    return ""


def scan(min_art=6):
    defs = definitions() + definitions_text()
    assert len(LOC) == len(defs)
    defw = [re.findall(r"[а-яё]+", d) for d in defs]
    pair = re.compile(rf"\b({ADJ})\s+((?:{'|'.join(NOUNS)})[а-яё]*)", re.I)
    cnt = defaultdict(lambda: dict(arts=set(), sum_arts=set(), docs=set(), total=0, ex=""))
    for doc, art, text in articles():
        if (doc == "НК" and art in NK_DEF) or (doc != "НК" and art == 1) or re.match(r"\s*Статья [\d-]+\.[^\n]*\n\s*(Исключ|Утратил)", text):
            continue
        for ln in text.split("\n")[1:]:
            for m in pair.finditer(ln):
                a, n = m.group(1).lower(), m.group(2).lower()
                if a.startswith(("следующ", "настоящ", "указанн", "соответству", "данн", "друг", "каждый", "иной", "иные", "иных", "такой", "такие", "таких", "общ", "един", "один", "все", "эт", "перв", "втор", "трет", "четвёрт", "пят")):
                    continue
                k = (stem(a), stem(n, 4))
                c = cnt[k]; c["total"] += 1; c["arts"].add((doc, art)); c["docs"].add(doc)
                c.setdefault("form", f"{a} {n}")
                if re.search(SUM, ln, flags=re.I):
                    c["sum_arts"].add((doc, art))
                if not c["ex"]:
                    c["ex"] = f"{doc} ст. {art}: " + re.sub(r"\s+", " ", ln)[:120]
    rows = []
    for (sa, sn), c in cnt.items():
        if len(c["arts"]) < min_art:
            continue
        основание = find_def(c["form"].split()[0], sn, defw, defs)
        defined = bool(основание)
        rows.append(dict(оборот=c["form"], определён_в_словаре=defined, основание=основание[:160], повторов=c["total"], статей=len(c["arts"]),
                         статей_со_словами_о_сумме=len(c["sum_arts"]), акты=",".join(sorted(c["docs"])), пример=c["ex"]))
    rows.sort(key=lambda r: (r["определён_в_словаре"], -r["статей"]))
    return rows, len(defs)


def main():
    rows, nd = scan()
    out = ROOT / "docs" / "v3" / "opredelennost_terminy.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    und = [r for r in rows if not r["определён_в_словаре"]]
    print(f"определений в словарях: {nd}; оборотов в 6+ статьях: {len(rows)}; без определения: {len(und)}")
    return rows, nd


if __name__ == "__main__":
    main()
