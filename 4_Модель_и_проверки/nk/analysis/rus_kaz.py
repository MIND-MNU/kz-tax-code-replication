"""Сверка русского и казахского текстов НК (пункт 11.4): числа по статьям."""
import re
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "sources"
_NUM = re.compile(r"\d[\d  ]*(?:[.,]\d+)?")
_LABEL = re.compile(r"^\s*\d+(?:-\d+)?\)\s*|^\s*\d+(?:-\d+)?\.\s*", re.M)


def split_articles(path, kaz: bool):
    head = re.compile(r"^(\d+(?:-\d+)?)[- ]бап\." if kaz else r"^Статья (\d+(?:-\d+)?)\.", re.M)
    t = Path(path).read_text(encoding="utf-8")
    ms = list(head.finditer(t))
    return {m.group(1): t[m.end(): ms[i + 1].start() if i + 1 < len(ms) else len(t)] for i, m in enumerate(ms)}


_UNIT = re.compile(r"^\s*(?:%|процент|пайыз|-?крат|еселен|дн|календарн|рабоч|жұмыс|күнтізбелік|күн|месяц|ай\b|айдан|лет\b|года\b|год\b|жыл|МРП|айлық|есептік|раз\b|есе|тенге|теңге|тг|баллов|балл)", re.I)
_REF_BEFORE = re.compile(r"(?:статьи|статье|статьей|статью|статьями|статей|пункт\w*|подпункт\w*|абзац\w*|част\w*|глав\w*|раздел\w*|параграф\w*)\s*$")
_REF_AFTER = re.compile(r"^(?:-?(?:ба[пб]|тарау|бөлім|параграф|тармақ|тармақш|абзац|бөл)\w*|\s*\))", re.I)


def numbers(text: str) -> Counter:
    """Значимые числа статьи: суммы и пороги (десятичные, с разрядами через пробел), числа при единицах (процент, дни, месяцы, годы, МРП);
    номера ссылок (статья, пункт, подпункт, бап, тармақ) и годы дат не считаются."""
    t = _LABEL.sub("", text)
    out = Counter()
    for m in _NUM.finditer(t):
        raw = m.group(0)
        s = re.sub(r"[  ]", "", raw).replace(",", ".").strip(".")
        if not s:
            continue
        before = t[max(0, m.start() - 40): m.start()]
        after = t[m.start() + len(raw.rstrip()):  m.start() + len(raw.rstrip()) + 24]
        if _REF_BEFORE.search(before) or _REF_AFTER.match(after):
            continue
        # дата: 01.07.2026 и «2026 года»
        if re.match(r"^(?:19|20)\d\d$", s) and re.match(r"^\s*(?:года|жыл|ж\.)", after):
            continue
        if re.match(r"^\d{1,2}\.\d{1,2}$", s) and re.match(r"^\.\d{4}", after):
            continue
        grouped = bool(re.search(r"\d[  ]\d", raw.strip()))
        if "." in s or grouped or _UNIT.match(after):
            out[s] += 1
    return out


def compare(ru_file="nk2025_rus.txt", kz_file="nk2025_kaz.txt"):
    ru = split_articles(SRC / ru_file, False)
    kz = split_articles(SRC / kz_file, True)
    rows = []
    for k in sorted(set(ru) | set(kz), key=lambda x: [int(p) for p in x.split("-")]):
        if k not in ru or k not in kz:
            rows.append((k, "нет статьи в " + ("рус" if k not in ru else "каз"), "", ""))
            continue
        a, b = numbers(ru[k]), numbers(kz[k])
        if a != b:
            rows.append((k, "числа", " ".join(sorted((a - b).elements())), " ".join(sorted((b - a).elements()))))
    return ru, kz, rows


NOTE_ART = "848"   # СК: сноски «263-бап» (note_art="263"); НК: сноски о вводе в действие («статьей 848») есть в казахском тексте и отсутствуют в русском: отдельный учёт (nk/analysis/tekst.py)
_ART = re.compile(r"стат(?:ья|ьи|ье|ьей|ью|ьями|ьям|ьях|ей)\s+(\d+(?:-\d+)?)(?!\d)")
_ART_TAIL = re.compile(r"\s*(?:,|и|или|–|-)\s*(\d+(?:-\d+)?)(?![\d)]|\s*(?:%|процент))")
_KAZ_ART = re.compile(r"(\d+(?:-\d+)?)-ба(?:п|б)\w*")


def article_refs_ru(text: str) -> Counter:
    """Номера статей, названных в русском тексте («статьей 399», «статьями 222, 223 и 224»): перечень разбирается линейно, без вложенных повторов."""
    out = Counter()
    for m in _ART.finditer(text):
        out[m.group(1)] += 1
        pos = m.end()
        while True:
            t = _ART_TAIL.match(text, pos)
            if not t:
                break
            out[t.group(1)] += 1
            pos = t.end()
    return out


_KAZ_HEAD = re.compile(r"(?:,|және|немесе|–|-)\s*$")
_KAZ_PREV = re.compile(r"(\d+(?:-\d+)?)\s*$")


def article_refs_kz(text: str) -> Counter:
    """Номера статей в казахском тексте («339-бабына»; в перечне «338, 341-баптарда» берутся и номера слева от запятой, союза «және», тире)."""
    out = Counter()
    for m in _KAZ_ART.finditer(text):
        out[m.group(1)] += 1
        pos = m.start()
        while True:
            h = _KAZ_HEAD.search(text[max(0, pos - 12):pos])
            if not h:
                break
            cut = pos - 12 + h.start() if pos >= 12 else h.start()
            pv = _KAZ_PREV.search(text[max(0, cut - 12):cut])
            if not pv:
                break
            out[pv.group(1)] += 1
            pos = max(0, cut - 12) + pv.start()
    return out


def compare_refs(ru_file="nk2025_rus.txt", kz_file="nk2025_kaz.txt", note_art=NOTE_ART):
    """Статьи, где множества номеров статей-отсылок различаются: (статья, только в русском, только в казахском)."""
    ru = split_articles(SRC / ru_file, False)
    kz = split_articles(SRC / kz_file, True)
    rows = []
    keys = sorted(set(ru) & set(kz), key=lambda x: [int(p) for p in x.split("-")])
    for i, k in enumerate(keys):
        a, b = article_refs_ru(ru[k]), article_refs_kz(kz[k])
        nxt = keys[i + 1] if i + 1 < len(keys) else k    # заголовок следующей статьи попадает в конец текста (артефакт разбора)
        for x in (k, nxt, note_art):
            a.pop(x, None)
            b.pop(x, None)
        if a != b:
            rows.append((k, sorted((a - b).elements()), sorted((b - a).elements())))
    return rows


# --- Номера пунктов и подпунктов в отсылках (Б3-12, Б3-14) ---
_N = r"\d+(?:-\d+)?"
_RU_P = re.compile(r"пункт(?:а|у|ом|е|ы|ов|ам|ами|ах)?[ \t]+(" + _N + r")(?![\d)])((?:\s*(?:,|и|или|–|-)\s*" + _N + r"(?![\d)]))*)")
_RU_S = re.compile(r"подпункт(?:а|у|ом|е|ы|ов|ам|ами|ах)?\s+(" + _N + r")\)((?:\s*(?:,|и|или|–|-)\s*" + _N + r"\))*)")
_KZ_P = re.compile(r"((?:" + _N + r"\s*(?:,|және|немесе|–|-)\s*)*" + _N + r")-тарма[қғ](?!ш)\w*")
_KZ_S = re.compile(r"((?:" + _N + r"\)\s*(?:,|және|немесе|–|-)\s*)*" + _N + r"\))\s*тармақша\w*|\b(" + _N + r")-тармақша\w*")
_KZ_NOTE = re.compile(r"қолданыста болады|қолданысқа енгізіледі|Ескерту\.|осы Кодекстің 848-бабымен|қараңыз|ЗҚАИ")


def subpoint_refs_ru(text: str) -> Counter:
    """Номера пунктов («пункта 2», «пунктами 3 и 4») и подпунктов («подпунктами 1), 2) и 5)») русского текста; ключи 'п2', 'пп5'. Пробел перед номером не включает перевод строки
    (иначе «пунктов» в конце строки и номер следующей строки дают ложную ссылку)."""
    c = Counter()
    for m in _RU_P.finditer(text):
        for n in re.findall(_N, m.group(1) + m.group(2)):
            c["п" + n] += 1
    for m in _RU_S.finditer(text):
        for n in re.findall(_N, m.group(1) + m.group(2)):
            c["пп" + n] += 1
    return c


def subpoint_refs_kz(text: str) -> Counter:
    """То же в казахском тексте: «2-тармағында», «1), 2) және 4) тармақшаларында», «1-тармақшасында»."""
    c = Counter()
    for m in _KZ_P.finditer(text):
        for n in re.findall(_N, m.group(1)):
            c["п" + n] += 1
    for m in _KZ_S.finditer(text):
        for n in re.findall(_N, m.group(1) or m.group(2)):
            c["пп" + n] += 1
    return c


def compare_subrefs(ru_file="nk2025_rus.txt", kz_file="nk2025_kaz.txt"):
    """Статьи, где счёт номеров пунктов и подпунктов в отсылках различается: (статья, только в русском, только в казахском). Строки примечаний Әділет («Подпункт N) действует до ...»,
    «ЗҚАИ-ның ескертпесі! ... қараңыз», «Ескерту. ...») из счёта убраны (в обоих текстах)."""
    from nk.analysis.otsylki import NOTE
    ru = split_articles(SRC / ru_file, False)
    kz = split_articles(SRC / kz_file, True)
    rows = []
    for k in sorted(set(ru) & set(kz), key=lambda x: [int(p) for p in x.split("-")]):
        tr = "\n".join(ln for ln in ru[k].split("\n") if not NOTE.search(ln))
        tk = "\n".join(ln for ln in kz[k].split("\n") if not _KZ_NOTE.search(ln))
        a, b = subpoint_refs_ru(tr), subpoint_refs_kz(tk)
        if a != b:
            rows.append((k, dict(a - b), dict(b - a)))
    return rows


def numbers_seq(text: str) -> list:
    """Те же значимые числа, что в numbers(), но в порядке текста (для проверки порядка: таблица или перечень, где набор чисел совпал, а порядок нет)."""
    t = _LABEL.sub("", text)
    out = []
    for m in _NUM.finditer(t):
        raw = m.group(0)
        s = re.sub(r"[  ]", "", raw).replace(",", ".").strip(".")
        if not s:
            continue
        before = t[max(0, m.start() - 40): m.start()]
        after = t[m.start() + len(raw.rstrip()): m.start() + len(raw.rstrip()) + 24]
        if _REF_BEFORE.search(before) or _REF_AFTER.match(after):
            continue
        if re.match(r"^(?:19|20)\d\d$", s) and re.match(r"^\s*(?:года|жыл|ж\.)", after):
            continue
        if re.match(r"^\d{1,2}\.\d{1,2}$", s) and re.match(r"^\.\d{4}", after):
            continue
        grouped = bool(re.search(r"\d[  ]\d", raw.strip()))
        if "." in s or grouped or _UNIT.match(after):
            out.append(s)
    return out


def compare_order(ru_file="nk2025_rus.txt", kz_file="nk2025_kaz.txt"):
    """Статьи, где набор значимых чисел в русском и казахском текстах совпал, а порядок нет: (статья, число чисел). Так видна перестановка ячеек таблицы или перепутанный порядок
    пороги и ставок (Б3-12: «таблицы по ячейкам»)."""
    ru = split_articles(SRC / ru_file, False)
    kz = split_articles(SRC / kz_file, True)
    rows = []
    for k in sorted(set(ru) & set(kz), key=lambda x: [int(p) for p in x.split("-")]):
        a, b = numbers_seq(ru[k]), numbers_seq(kz[k])
        if a != b and sorted(a) == sorted(b):
            rows.append((k, len(a)))
    return rows


def table_778_2027():
    """НК ст. 778 п. 1 пп. 2) (нефть, с 1 января 2027 года): таблица ставок 10 строк x 19 цен. В русском тексте одна таблица, в казахском две части (8 цен и «Кестенің жалғасы» 11 цен): строка = часть 1 + часть 2.
    Возвращает (строки русского текста, строки казахского текста) как {номер: (подпись объёма, [ставки в %])}."""
    ru = split_articles(SRC / "nk2025_rus.txt", False)["778"]
    kz = split_articles(SRC / "nk2025_kaz.txt", True)["778"]
    i = ru.index("2) с 1 января 2027"); tr = ru[i: ru.index("В случае", i)]
    p = re.split(r"\n(\d+)\.\n", tr)[1:]
    rr = {p[k]: (p[k + 1].split("\n")[0], re.findall(r"(\d+)%", p[k + 1])) for k in range(0, len(p), 2)}
    i = kz.index("2) 2027"); tk = kz[i: kz.index("Мұнайды", i)]
    a, b = tk.split("Кестенің жалғасы")
    p = re.split(r"\n(\d+)\.\n", a)[1:]
    vals = re.findall(r"(\d+)%", b)
    cont = [vals[11 * n: 11 * n + 11] for n in range(len(vals) // 11)]
    rk = {p[k]: (p[k + 1].split("\n")[0], re.findall(r"(\d+)%", p[k + 1]) + cont[k // 2]) for k in range(0, len(p), 2)}
    return rr, rk


_ROW = re.compile(r"\n(\d+)\.?\n")
_CELL = re.compile(r"\d[\d  ]*(?:[.,]\d+)?")


def _table_rows(text):
    """Строки таблицы: подряд идущие номера 1, 2, 3 ... на отдельных строках (в казахском тексте после номера иногда нет точки: «10»).
    Номер ищется только как следующий по порядку, поэтому число-ячейка на отдельной строке («38») строку не разрывает."""
    starts, pos, exp = [], 0, 1
    while True:
        m = re.compile(r"\n%d\.?\n" % exp).search(text, pos)
        if not m:
            break
        starts.append((exp, m.start(), m.end()))
        pos, exp = m.end(), exp + 1
    return {n: text[e: starts[i + 1][1] if i + 1 < len(starts) else len(text)] for i, (n, _, e) in enumerate(starts)}


def _cells(x):
    return sorted(re.sub(r"[  ]", "", m).replace(",", ".") for m in _CELL.findall(x))


def compare_table_cells(ru_file="nk2025_rus.txt", kz_file="nk2025_kaz.txt"):
    """Б3-49 п. 5 (11.4): сверка ячеек таблиц по строкам-числам. Таблица = не менее 3 строк подряд с номерами 1, 2, 3 ...
    Для каждой строки сравнивается набор чисел русского и казахского текстов. Возвращает (число статей с таблицами, число ячеек (чисел в русском тексте), список расхождений (статья, строка, русские, казахские))."""
    ru = split_articles(SRC / ru_file, False)
    kz = split_articles(SRC / kz_file, True)
    arts = cells = 0
    bad = []
    for k in ru:
        if k not in kz:
            continue
        a, b = _table_rows(ru[k]), _table_rows(kz[k])
        if len(a) < 3 and len(b) < 3:
            continue
        arts += 1
        for n in sorted(set(a) | set(b)):
            ca, cb = _cells(a.get(n, "")), _cells(b.get(n, ""))
            cells += len(ca)
            if ca != cb:
                bad.append((k, n, ca, cb))
    return arts, cells, bad


if __name__ == "__main__":
    ru, kz, rows = compare()
    print(len(ru), len(kz), len(rows))
    for r in rows[:60]:
        print(r)
