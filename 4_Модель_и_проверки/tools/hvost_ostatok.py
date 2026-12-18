"""11.40м-хвост: пометки модели без строки разбора, по акту и диапазону статей.

Пометки: docs/v3/llm_opredelennost/{nk,sk,osms}.jsonl (одна строка на статью или её часть, пометки в поле «места»:
«пункт», «цитата», «вид», «влияет_на_сумму», «почему»). Разбор: docs/v3/opredelennost_model_razbor.csv
(столбцы: акт, статья, пункт, вид, суть пометки, сверка с реестрами, итог).

Пометка считается разобранной, если у той же статьи того же акта есть строка разбора, у которой
1) пункт совпадает после приведения записи («подпункт», «подп.» к «пп.», «пункт» к «п.»), либо
2) набор «пункт, подпункт, часть, абзац» строки вложен в набор пометки или наоборот (строка «п. 1» покрывает
   пометку «п. 1 пп. 3)»; строка «п. 3-1» пометку «п. 3» не покрывает; «п. 6)» со скобкой читается как «пп. 6)»), либо
3) первые 30 знаков цитаты пометки есть в столбцах «суть пометки» или «итог», либо
4) строка без номера пункта, с пометкой «кластер» или «вся статья» (слабое совпадение, выводится с ключом --slabye).
С ключом --skrytye скрипт печатает пометки, которые правило 2 считает покрытыми, хотя строки с тем же набором
«пункт, подпункт, часть, абзац» нет и цитата пометки в строках не встречается (покрытие только вложением: строка «п. 1»
и пометка «п. 3 п. 1)»), а с ключом --skrytye-vse ещё и пометки пункта, у которого пометок больше, чем строк с тем же набором
(одна строка на несколько пометок разного предмета). Такие пометки надо проверить чтением: тот ли предмет у строки.
Сравнение записи пункта подстрокой не применяется: оно давало ложные совпадения («п. 3» с «п. 3-1», «п. 2» с «п. 1 пп. 2)»).

Ключ --strogo: строгий счёт «одна пометка, одна строка» на тех же ключах (_klyuch, как у --skrytye): строка подходит пометке,
если у неё тот же набор пункта, или запись пункта строки начинается с записи пометки (дописанное пояснение, «(по тексту: ...)»),
или в строке есть первые 30 знаков цитаты; пометки статьи и подходящие строки сопоставляются паросочетанием наибольшего размера,
одна строка закрывает одну пометку; пометке, у которой есть своя строка (суть строки дословно равна её «почему»), эта строка
закрепляется до паросочетания и соседним пометкам не достаётся (А4-64 п. 2). Пометка без пары разобрана, если в журнале исполнителя (docs/v3/journal_*.md) есть запись
«пометка [акт] ст. N <пункт> [«начало цитаты»] (...) покрыта строкой M» со строкой M той же статьи: запись с цитатой закрывает именно
эту пометку, без цитаты одну свободную пометку с тем же набором пункта (нет такой: с вложенным набором, затем с тем же набором
при «ч.» вместо «абз.»). Запись с цитатой пометки, у которой своя строка уже есть, пустая: ничего не закрывает и печатается
списком «пустая запись журнала»; так же запись без цитаты на строку, которая своя у пометки того же пункта (соседнюю пометку
пункта запись должна назвать началом цитаты). Печатаются пометки строгого остатка, пустые записи и число закрытых журналом.

В пометках номер статьи с дефисом обрезан (ст. 102-1 Соцкодекса записана как 102, ст. 195-1...195-5 как 195):
настоящую статью скрипт находит по цитате в файлах sources/ и печатает имя файла.

Запуск:
  python3 tools/hvost_ostatok.py nk 7 260 --summa            # НК, ст. 7-260, только «влияет на сумму»
  python3 tools/hvost_ostatok.py sk 1 263 --bez-summy --schet  # только счёт по статьям
  python3 tools/hvost_ostatok.py nk 261 518 --summa --tekst    # с абзацем нормы (рус и каз) и строками разбора статьи
  python3 tools/hvost_ostatok.py nk 7 260 --summa --strogo     # строгий остаток с учётом записей журналов «покрыта строкой M»
Файлы скрипт не меняет.
"""
import argparse
import collections
import csv
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAZBOR = os.path.join(ROOT, "docs", "v3", "opredelennost_model_razbor.csv")
POMETKI = os.path.join(ROOT, "docs", "v3", "llm_opredelennost")
RUS = {"nk": "sources/nk", "sk": "sources/social", "osms": "sources/osms"}
KAZ = {"nk": "sources/nk2025_kaz.txt", "sk": "sources/social_kaz.txt", "osms": "sources/osms_kaz.txt"}


def _privesti(p):
    p = p.lower().replace("подпункт", "пп").replace("подп", "пп").replace("пункт", "п")
    return p.replace("часть", "ч").replace("абзац", "абз").replace("абз.", "абз")


def toks(p):
    """Набор «п1, пп3, ч2, абз4» из записи пункта."""
    return {k + v for k, v, _ in re.findall(r"(пп|п|ч|абз)\.?\s*(\d+(?:-\d+)?)(\)?)", _privesti(p))}


def toks_pp(p):
    """То же, но «п. 6)» со скобкой читается как подпункт «пп. 6)» (так записаны пометки у статей без нумерованных пунктов),
    а список «пп. 1), 8), 9)» даёт все три подпункта."""
    p = _privesti(p)
    t = {("пп" if k == "п" and skobka else k) + v for k, v, skobka in re.findall(r"(пп|п|ч|абз)\.?\s*(\d+(?:-\d+)?)(\)?)", p)}
    for spisok in re.findall(r"пп\.?\s*((?:\d+(?:-\d+)?\)(?:\s*,\s*|\s+и\s+)?)+)", p):   # список «пп. 1), 8), 9)»
        t |= {"пп" + v for v in re.findall(r"(\d+(?:-\d+)?)\)", spisok)}
    return t


def norm(p):
    p = p.lower().replace("подпункт", "пп").replace("подп", "пп").replace("пункт", "п")
    return re.sub(r"[\s\.,;()«»]", "", p)


def art_int(s):
    m = re.match(r"\d+", s)
    return int(m.group()) if m else -1


def load_rows(path=RAZBOR):
    """{(акт, статья): [(номер строки файла, строка-список)]}; первая строка файла (шапка) имеет номер 1."""
    rows = collections.defaultdict(list)
    with open(path, encoding="utf8") as f:
        for i, r in enumerate(csv.reader(f), 1):
            if i > 1 and len(r) >= 7:
                rows[(r[0], r[1])].append((i, r))
    return rows


def match(mark, rs):
    """(номер строки разбора или None, 'точное' | 'слабое' | '')."""
    tm, tmp, nm = toks(mark["пункт"]), toks_pp(mark["пункт"]), norm(mark["пункт"])
    q = re.sub(r"\s+", " ", mark.get("цитата", ""))[:30].lower()
    for i, r in rs:
        tr, trp = toks(r[2]), toks_pp(r[2])
        if (norm(r[2]) == nm or (tm and tr and (tm <= tr or tr <= tm)) or (tmp and trp and (tmp <= trp or trp <= tmp))
                or (q and q in (r[4] + r[6]).lower())):
            return i, "точное"
    for i, r in rs:
        if not toks(r[2]) or "кластер" in (r[4] + r[6]).lower() or "вся статья" in (r[2] + r[4]).lower():
            return i, "слабое"
    return None, ""


def _files(akt, art):
    """Файлы русского текста статьи: сама статья и статьи с тем же номером через дефис (102 и 102-1)."""
    d = os.path.join(ROOT, RUS[akt])
    m = re.match(r"(\d+)(?:-(\d+))?$", art)
    if not m:
        return []
    n = int(m.group(1))
    if m.group(2):
        return [f for f in (os.path.join(d, f"st_{n:04d}_{m.group(2)}.txt"), os.path.join(d, f"st_{n}_{m.group(2)}.txt")) if os.path.exists(f)]
    return [f for f in [os.path.join(d, f"st_{n:04d}.txt")] + sorted(glob.glob(os.path.join(d, f"st_{n}_*.txt")))
            + sorted(glob.glob(os.path.join(d, f"st_{n:04d}_*.txt"))) if os.path.exists(f)]


def _sq(s):
    return re.sub(r"\s+", " ", s.replace("...", "").replace("…", "")).strip()


def locate(akt, art, quote):
    """(файл, номер строки, строка) русского текста с началом цитаты; (None, None, None), если цитаты нет."""
    q = _sq(quote)
    for ln in (len(q), 60, 40, 25):
        if not q[:ln]:
            continue
        for f in _files(akt, art):
            with open(f, encoding="utf8") as fh:
                for i, line in enumerate(fh.read().split("\n"), 1):
                    if q[:ln] in _sq(line):
                        return os.path.relpath(f, ROOT), i, line
    return None, None, None


_KAZ_CACHE = {}


def kaz_line(akt, rus_file, rus_no):
    """Строка государственного текста с тем же смещением от начала статьи (подсказка: сверять глазами)."""
    lines = _KAZ_CACHE.setdefault(akt, open(os.path.join(ROOT, KAZ[akt]), encoding="utf8").read().split("\n"))
    m = re.search(r"st_0*(\d+)(?:_(\d+))?\.txt$", rus_file)
    art = m.group(1) + (f"-{m.group(2)}" if m.group(2) else "")
    starts = [i for i, l in enumerate(lines) if re.match(rf"^{re.escape(art)}-бап\.", l)]
    if not starts:
        return None, None
    k = starts[-1] + rus_no - 1
    return (k + 1, lines[k]) if k < len(lines) else (None, None)


def _klyuch(p):
    return frozenset(toks_pp(p)) or norm(p)


def skrytye(akt, lo, hi, summa=None, rows=None, vse=False):
    """Пометки с «точным» совпадением, у которых нет строки разбора с тем же набором пункта и цитата не встречается
    в строках (вид «вложение»); vse=True: ещё пометки пункта, где пометок больше, чем строк с тем же набором (вид «пометок N, строк M»)."""
    rows = load_rows() if rows is None else rows
    byart = collections.defaultdict(list)
    with open(os.path.join(POMETKI, f"{akt}.jsonl"), encoding="utf8") as f:
        for line in f:
            d = json.loads(line)
            if lo <= art_int(d["статья"]) <= hi:
                byart[d["статья"]] += d.get("места") or []
    out = []
    for art, ms in byart.items():
        rs = rows.get((akt, art), [])
        vsego = collections.Counter(_klyuch(m["пункт"]) for m in ms)
        for m in ms:
            if summa is not None and bool(m.get("влияет_на_сумму")) != summa:
                continue
            hit, how = match(m, rs)
            if how != "точное":
                continue
            q = re.sub(r"\s+", " ", m.get("цитата", ""))[:30].lower()
            if q and any(q in (r[4] + r[6]).lower() for _, r in rs):
                continue
            k = _klyuch(m["пункт"])
            same = [i for i, r in rs if _klyuch(r[2]) == k]
            if not same:
                out.append({"акт": akt, "статья": art, "строка разбора": hit, "вид совпадения": "вложение", **m})
            elif vse and vsego[k] > len(same):
                out.append({"акт": akt, "статья": art, "строка разбора": same[0],
                            "вид совпадения": f"пометок {vsego[k]}, строк {len(same)}", **m})
    return out


ZHURNALY = os.path.join(ROOT, "docs", "v3")
_AKT_SLOVO = {"нк": "nk", "ск": "sk", "осмс": "osms", "nk": "nk", "sk": "sk", "osms": "osms"}
_ZH_RE = re.compile(r"пометк([аи])\s+(?:(НК|СК|ОСМС|nk|sk|osms)\s+)?ст\.\s*(\d+(?:-\d+)?)\s*(.*?)\s*покрыт[аы]\s+строкой\s+(\d+)", re.I)
_CHISLA = {"одна": 1, "один": 1, "две": 2, "два": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6, "семь": 7}


def zhurnal_pokryto(paths=None):
    """Записи журналов «пометка [акт] ст. N <пункт> [«начало цитаты пометки»] [(пояснение)] покрыта строкой M» и
    «пометки ст. N <пункт> («цитата», «цитата») покрыты строкой M»: [(акт, статья, пункт, [цитаты], число пометок, строка M, файл:строка)].
    Акт по умолчанию НК. Число пометок: 1 у «пометка»; у «пометки» сумма числительных в записи («две ..., одна ...»), иначе число
    цитат, иначе 2. Пояснение в скобках, которое начинается не с цифры, из записи пункта убирается; цитаты берутся до слов «покрыта строкой».
    Строки «покрыты строками M, N» (сводка уже записанного) не учитываются."""
    paths = sorted(glob.glob(os.path.join(ZHURNALY, "journal_*.md"))) if paths is None else paths
    out = []
    for p in paths:
        with open(p, encoding="utf8") as f:
            for n, line in enumerate(f, 1):
                for m in _ZH_RE.finditer(line):
                    zap = m.group(4)
                    citaty = [_sq(q) for q in re.findall(r"«([^»]+)»", zap)]
                    if m.group(1) == "а":
                        chislo = 1
                        citaty = citaty[:1]
                    else:
                        slova = sum(_CHISLA.get(w, 0) for w in re.findall(r"[а-яё]+", zap.lower()))
                        chislo = slova or len(citaty) or 2
                    zap = re.sub(r"«([^»]*)»", lambda q: q.group(1) if re.match(r"\s*(п|пп|ч|абз)\.", q.group(1)) else "", zap)
                    punkt = re.sub(r"\s*\((?=[^\d\s])[^()]*\)", "", zap).strip(" ,:;")
                    akt = _AKT_SLOVO[(m.group(2) or "нк").lower()]
                    out.append((akt, m.group(3), punkt, citaty, chislo, int(m.group(5)), f"{os.path.relpath(p, ROOT)}:{n}"))
    return out


def _podhodit(punkt, k, q, r):
    """Строка r подходит пометке: тот же набор пункта (_klyuch, как у --skrytye), запись пункта строки начинается с записи
    пометки (исполнитель 20 дописывал «(по тексту: ...)») или в строке есть первые 30 знаков цитаты пометки."""
    zs, zp = _sq(r[2]).lower(), _sq(punkt).lower()
    # запись строки = запись пометки с дописанным пояснением («п. 3 (по тексту: ...)», «п. 1 пп. 1)»); «п. 1» не начало «п. 10»
    nachalo = bool(zp) and zs.startswith(zp) and not zs[len(zp):len(zp) + 1].isdigit()
    return _klyuch(r[2]) == k or nachalo or bool(q and q in (r[4] + r[6]).lower())


def _paru(marks, rs):
    """Наибольшее паросочетание «одна пометка, одна строка» по статье (подходит ли строка, решает _podhodit). {индекс пометки: номер строки}."""
    fit = []
    for m in marks:
        k = _klyuch(m["пункт"])
        q = re.sub(r"\s+", " ", m.get("цитата", ""))[:30].lower()
        fit.append([i for i, r in rs if _podhodit(m["пункт"], k, q, r)])
    owner = {}

    def aug(j, seen):
        for i in fit[j]:
            if i not in seen:
                seen.add(i)
                if i not in owner or aug(owner[i], seen):
                    owner[i] = j
                    return True
        return False

    for j in range(len(marks)):
        aug(j, set())
    return {j: i for i, j in owner.items()}


def _svoi_stroki(ms, rs):
    """{индекс пометки: номер строки}: своя строка пометки, у которой суть (столбец «суть пометки») дословно, без учёта пробелов,
    равна «почему» пометки; одна строка на одну пометку (А4-64 п. 2)."""
    zanyato, out = set(), {}
    for j, mk in enumerate(ms):
        pochemu = _sq(mk.get("почему", "")).lower()
        if not pochemu:
            continue
        for i, r in rs:
            if i not in zanyato and _sq(r[4]).lower() == pochemu:
                out[j] = i
                zanyato.add(i)
                break
    return out


def strogij(akt, lo, hi, summa=None, rows=None, zhurnal=None, pustye=None):
    """Строгий остаток: пометки без своей строки при сопоставлении «одна пометка, одна строка» (_paru по статье) и без записи
    журнала «покрыта строкой M» (запись учитывается, только если строка M есть в разборе у той же статьи).
    Порядок: 0) пометке, у которой есть своя строка (суть строки дословно равна её «почему», _svoi_stroki), эта строка
    закрепляется первой и другим пометкам не достаётся; 1) запись журнала с началом цитаты пометки в «ёлочках» закрывает именно
    эту пометку (до паросочетания); если все пометки с этой цитатой уже имеют свою строку, запись пустая: ничего не закрывает
    и попадает в список pustye (А4-64 п. 2: раньше такая запись освобождала строку для соседней пометки без проверки предмета);
    запись без цитаты на строку M, которая своя у пометки того же пункта, тоже пустая: она говорит о пометке со своей строкой,
    а соседнюю пометку того же пункта нужно назвать в записи началом цитаты;
    2) паросочетание оставшихся пометок с оставшимися строками; 3) запись без цитаты закрывает одну свободную пометку той же
    статьи с тем же набором пункта (нет такой: с вложенным набором; запись без пункта: любую).
    Возвращает (остаток, покрытые): у пометки остатка поле «кандидаты» (строки статьи, которые ей подходят), у покрытой «покрыта»
    (номер строки) и «запись» (файл журнала и строка). pustye (список, если передан): пустые записи журнала
    {«акт», «статья», «покрыта», «запись», «цитата записи», «своя строка»}."""
    rows = load_rows() if rows is None else rows
    zhurnal = zhurnal_pokryto() if zhurnal is None else zhurnal
    byart = collections.defaultdict(list)
    with open(os.path.join(POMETKI, f"{akt}.jsonl"), encoding="utf8") as f:
        for line in f:
            d = json.loads(line)
            if lo <= art_int(d["статья"]) <= hi:
                byart[d["статья"]] += d.get("места") or []
    zh = collections.defaultdict(list)
    for z in zhurnal:
        if z[0] == akt:
            zh[z[1]].append(z[2:])     # (пункт, [цитаты], число пометок, строка, где)
    ost, pokr = [], []
    for art, ms in byart.items():
        rs = rows.get((akt, art), [])
        nomera = {i for i, _ in rs}
        zapisi = [z for z in zh.get(art, []) if z[3] in nomera]
        svoi = _svoi_stroki(ms, rs)
        zakryto, bez_citaty = {}, []
        for punkt, citaty, chislo, m, gde in zapisi:
            najdeno = 0
            for c in citaty:
                po_citate = [j for j, mk in enumerate(ms) if c.lower() in _sq(mk.get("цитата", "")).lower()]
                kand = [j for j in po_citate if j not in zakryto and j not in svoi]
                if kand:
                    zakryto[kand[0]] = (m, gde)
                elif po_citate and all(j in svoi for j in po_citate):
                    if pustye is not None and (summa is None or bool(ms[po_citate[0]].get("влияет_на_сумму")) == summa):
                        pustye.append({"акт": akt, "статья": art, "покрыта": m, "запись": gde, "цитата записи": c,
                                       "своя строка": svoi[po_citate[0]]})
                else:
                    continue    # цитата не найдена у пометок статьи (или её пометка уже закрыта): запись не считается
                najdeno += 1
            bez_citaty += [(punkt, m, gde)] * max(chislo - najdeno, 0)
        rest = [j for j in range(len(ms)) if j not in zakryto and j not in svoi]
        zanyato = set(svoi.values())
        para = _paru([ms[j] for j in rest], [(i, r) for i, r in rs if i not in zanyato])
        free = [rest[k] for k in range(len(rest)) if k not in para]
        vladelec = {i: j for j, i in svoi.items()}
        ch = lambda t: {x.replace("абз", "ч") for x in t}   # «ч. 1» и «абз. 1» в записях журналов и пометок взаимозаменяемы
        for punkt, m, gde in bez_citaty:
            k = toks_pp(punkt)
            x = vladelec.get(m)
            if x is not None:
                kx = toks_pp(ms[x]["пункт"])
                if not k or kx <= k or k <= kx or ch(kx) == ch(k):
                    # строка M своя у пометки x того же пункта, а цитаты в записи нет: запись говорит о самой x (её строка
                    # и так своя) и соседнюю пометку не закрывает; соседнюю надо назвать цитатой (А4-64 п. 2)
                    if pustye is not None and (summa is None or bool(ms[x].get("влияет_на_сумму")) == summa):
                        pustye.append({"акт": akt, "статья": art, "покрыта": m, "запись": gde, "цитата записи": "",
                                       "своя строка": m})
                    continue
            pods = ([j for j in free if _klyuch(ms[j]["пункт"]) == frozenset(k)] if k else free) or \
                   [j for j in free if k and (toks_pp(ms[j]["пункт"]) <= k or k <= toks_pp(ms[j]["пункт"]))] or \
                   [j for j in free if k and ch(toks_pp(ms[j]["пункт"])) == ch(k)]
            if pods:
                free.remove(pods[0])
                zakryto[pods[0]] = (m, gde)
        for j, (m, gde) in zakryto.items():
            if summa is None or bool(ms[j].get("влияет_на_сумму")) == summa:
                pokr.append({"акт": akt, "статья": art, "покрыта": m, "запись": gde, **ms[j]})
        for j in free:
            mk = ms[j]
            if summa is not None and bool(mk.get("влияет_на_сумму")) != summa:
                continue
            k = _klyuch(mk["пункт"])
            q = re.sub(r"\s+", " ", mk.get("цитата", ""))[:30].lower()
            kand = [i for i, r in rs if _podhodit(mk["пункт"], k, q, r)]
            ost.append({"акт": akt, "статья": art, "кандидаты": kand, "покрыта": None, **mk})
    return ost, pokr


def ostatok(akt, lo, hi, summa=None, rows=None, slabye=False):
    """Пометки акта в статьях lo..hi без строки разбора. summa: True, False или None (все)."""
    rows = load_rows() if rows is None else rows
    out = []
    with open(os.path.join(POMETKI, f"{akt}.jsonl"), encoding="utf8") as f:
        for line in f:
            d = json.loads(line)
            if not lo <= art_int(d["статья"]) <= hi:
                continue
            rs = rows.get((akt, d["статья"]), [])
            for m in d.get("места") or []:
                if summa is not None and bool(m.get("влияет_на_сумму")) != summa:
                    continue
                hit, how = match(m, rs)
                if hit is None or (slabye and how == "слабое"):
                    out.append({"акт": akt, "статья": d["статья"], "часть": d.get("часть", ""), "строка разбора": hit,
                                "совпадение": how, **m})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("akt", choices=sorted(RUS))
    ap.add_argument("ot", type=int)
    ap.add_argument("do", type=int)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--summa", action="store_true", help="только с отметкой «влияет на сумму»")
    g.add_argument("--bez-summy", action="store_true", help="только без отметки")
    ap.add_argument("--schet", action="store_true", help="только счёт по статьям")
    ap.add_argument("--tekst", action="store_true", help="абзац нормы (рус, каз) и строки разбора статьи")
    ap.add_argument("--slabye", action="store_true", help="показать и слабые совпадения (строка без пункта, кластер)")
    ap.add_argument("--skrytye", action="store_true", help="пометки, покрытые строкой только вложением набора пункта")
    ap.add_argument("--skrytye-vse", action="store_true", help="то же и пункты, где пометок больше, чем строк")
    ap.add_argument("--strogo", action="store_true", help="строгий остаток: одна пометка, одна строка, плюс записи журналов «покрыта строкой M»")
    a = ap.parse_args(argv)
    rows = load_rows()
    summa = True if a.summa else False if a.bez_summy else None
    if a.strogo:
        pustye = []
        ost, pokr = strogij(a.akt, a.ot, a.do, summa, rows, pustye=pustye)
        for x in ost:
            print(f"{a.akt} ст. {x['статья']} | {x['пункт']} | {x['вид']} | кандидаты {x['кандидаты']} | {x.get('цитата', '')[:80]}")
        for x in pustye:
            print(f"пустая запись журнала {x['запись']}: {a.akt} ст. {x['статья']}"
                  + (f" «{x['цитата записи']}»" if x["цитата записи"] else " (без цитаты)")
                  + f" покрыта строкой {x['покрыта']}: строка {x['своя строка']} своя у названной пометки, запись ничего не закрывает"
                  " (назвать цитатой пометку группы без своей строки)")
        print(f"итого строгий остаток: {len(ost)}; закрыто записями журналов: {len(pokr)}; пустых записей: {len(pustye)}"
              f" ({a.akt}, ст. {a.ot}-{a.do}"
              + (", влияет на сумму" if a.summa else ", без отметки" if a.bez_summy else "") + ")")
        return ost
    if a.skrytye or a.skrytye_vse:
        res = skrytye(a.akt, a.ot, a.do, summa, rows, a.skrytye_vse)
        for x in res:
            print(f"{a.akt} ст. {x['статья']} | {x['пункт']} | {x['вид совпадения']} | строка {x['строка разбора']} | {x.get('цитата', '')[:80]}")
        c = collections.Counter(x["вид совпадения"] == "вложение" for x in res)
        print(f"итого скрытых: {len(res)} (вложение {c[True]}, несколько пометок на строку {c[False]})")
        return res
    res = ostatok(a.akt, a.ot, a.do, summa, rows, a.slabye)
    if a.schet:
        c = collections.Counter(x["статья"] for x in res)
        print(", ".join(f"ст. {k}: {v}" for k, v in sorted(c.items(), key=lambda kv: art_int(kv[0]))))
    else:
        for x in res:
            f, n, line = locate(a.akt, x["статья"], x.get("цитата", ""))
            print(f"== {a.akt} ст. {x['статья']} | {x['пункт']} | {x['вид']} | сумма: {'да' if x.get('влияет_на_сумму') else 'нет'}"
                  + (f" | слабое совпадение со строкой {x['строка разбора']}" if x["строка разбора"] else ""))
            print(f"   почему: {x.get('почему', '')}")
            print(f"   цитата: {x.get('цитата', '')}")
            print(f"   место: {f} строка {n}" if f else "   место: цитата в тексте статьи не найдена (искать руками)")
            if len(_files(a.akt, x["статья"])) > 1:
                print("   у номера есть статьи через дефис (" + ", ".join(os.path.basename(p) for p in _files(a.akt, x["статья"])[1:])
                      + "): проверить, к какой относится пометка")
            if a.tekst and f:
                print(f"   рус: {line}")
                kn, kl = kaz_line(a.akt, f, n)
                if kn:
                    print(f"   каз (строка {kn} {KAZ[a.akt]}, по смещению): {kl}")
                for i, r in rows.get((a.akt, x["статья"]), []):
                    print(f"   уже в разборе: строка {i} | {r[2]} | {r[6][:90]}")
    print(f"итого без строки разбора: {len(res)} ({a.akt}, ст. {a.ot}-{a.do}"
          + (", влияет на сумму" if a.summa else ", без отметки" if a.bez_summy else "") + ")")
    return res


if __name__ == "__main__":
    main()
