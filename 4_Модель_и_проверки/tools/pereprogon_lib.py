"""Общие функции перепрогона (docs/v4/metodika_predlozheniya_2026-12-10.md, раздел 8): единицы, делёжка, нормы функции,
строки sources, разбор файлов карточек и находок, исполнение вызовов. Используют tools/pereprogon_*.py и tests/test_pereprogon_*.py.

Формат файла единицы (карточка функции, файл находки, файл аудитора): в начале строки шапки «# ключ: значение», затем CSV
(первая строка CSV это заголовок столбцов). Кодировка UTF-8, разделитель запятая.
"""
import ast
import builtins
import csv
import datetime
import decimal
import fractions
import functools
import glob
import hashlib
import importlib
import io
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
PP = ROOT / "docs" / "v5" / "pereprogon"
EXCLUDE = ("nk/analysis/", "nk/applied/", "nk/population/")
FINDING_FILES = ("docs/nahodki.md", "docs/v2/nahodki.md", "docs/v3/nahodki.md")   # публикация 1 (PLAN4.md, «Две публикации»)

# ---------- закрытые списки ----------
ITOG_KARTOCHKA = ("совпало", "расхождение", "не закодировано", "развилка", "на вызывающем", "без вызова", "служебная")
ITOG_NAHODKA = ("держится", "число не воспроизводится", "условие не названо", "опровергается нормой", "без числа: только текст",
                "вариант не выводится из текста")
ITOG_OTCHET = ("держится", "число не воспроизводится", "вне ядра: расчёт")   # и «опровергается частично: <что>» (оба списка)
VID_USLOVIYA = ("кто", "когда", "предел", "срок", "исключение", "документ", "объект", "ставка", "порядок", "иное")
KARTOCHKA_COLS = ["норма", "цитата", "sources", "вид условия", "вызов выполнено", "ожидаемое выполнено",
                  "вызов не выполнено", "ожидаемое не выполнено", "итог", "примечание"]
NAHODKA_COLS = ["вид", "что", "вызов", "по записи", "по сертификату", "по отчёту", "источник", "цитата", "примечание"]
NAHODKA_VID = ("число", "цитата", "прочитано", "поиск", "условие", "каз", "вариант")
VARIANT_RE = re.compile(r"вариант\w*\s+([АБВГ])\b|прочтени\w*\s+([АБВГ])\b")
RAZVILKA_RE = re.compile(r"\bР[\dА-Я.]*-?\d[\w.\-]*\d|\bР\d\b")
VARIANT_STROKA_RE = re.compile(r"^([АБВГ])\s*;\s*число записи:\s*(да|нет)\s*;\s*выводится из текста:\s*(да|нет|только частично:\s*\S.*)$")


def varianty_zapisi(record: str):
    """Варианты прочтения, которые называет запись: буквы «вариант А», «прочтение Б»; номер развилки Р... или слово «прочтени»
    без буквы означает два варианта (А и Б)."""
    bukvy = sorted({(m.group(1) or m.group(2)) for m in VARIANT_RE.finditer(record or "")})
    if RAZVILKA_RE.search(record or "") or re.search(r"прочтени", record or "", re.I) or bukvy:
        for b in "АБ":
            if b not in bukvy:
                bukvy.append(b)
    return sorted(bukvy)
VES = ("меняет вывод", "меняет число", "общее условие")      # вес строки «условие» (версия 2.1)
AUDIT_KEYS = ("проверка 1 цитаты", "проверка 2 условия", "проверка 3 ожидаемое", "вердикт")


def kartochka_itog_ok(itog: str) -> bool:
    itog = itog.strip()
    if itog in ("совпало", "расхождение", "не закодировано", "развилка"):
        return True
    return bool(re.match(r"^(на вызывающем|без вызова|служебная):\s*\S", itog))


# ---------- текст ----------
def norm(s: str) -> str:
    """Нормализация для сравнения цитат: та же, что tests/test_sertifikaty.py::norm (ё=е, кавычки, пробелы, регистр)."""
    s = s.replace("ё", "е").replace("Ё", "Е").replace(" ", " ").replace('\\"', '"')
    s = re.sub(r"[«»\"“”„]", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def parse_sources_ref(ref: str):
    """«sources/nk/st_0258.txt:11» или «...:11-14» -> (путь, начало, конец). Ошибка формата: ValueError."""
    m = re.fullmatch(r"\s*(sources/[\w./\-]+\.txt|sources/nk/_оглавление\.md):(\d+)(?:-(\d+))?\s*", ref)
    if not m:
        raise ValueError(f"ссылка на sources не по формату «sources/<файл>.txt:строка[-строка]»: {ref!r}")
    a = int(m.group(2))
    return m.group(1), a, int(m.group(3) or a)


def quote_in_sources(quote: str, ref: str):
    """None, если цитата входит в строки ref; иначе текст ошибки."""
    path, a, b = parse_sources_ref(ref)
    p = ROOT / path
    if not p.exists():
        return f"нет файла {path}"
    lines = p.read_text(encoding="utf-8").splitlines()
    if not (1 <= a <= b <= len(lines)):
        return f"строки {a}-{b} вне файла {path} ({len(lines)} строк)"
    if not quote.strip():
        return "цитата пуста"
    if norm(quote) not in norm(" ".join(lines[a - 1:b])):
        return f"цитата не входит в {path}:{a}-{b}"
    return None


# ---------- хеш и делёжка ----------
def h(uid: str) -> str:
    return hashlib.sha1(uid.encode("utf-8")).hexdigest()


def ispolnitel(uid: str, n: int) -> int:
    return int(h(uid)[:8], 16) % n + 1


def auditor(uid: str, m: int) -> int:
    return int(h(uid)[8:16], 16) % m + 1


def v_vyborke_b(uid: str) -> bool:
    """Выборка аудита слоя Б: каждая пятая карточка по хешу (детерминированно)."""
    return int(h(uid)[16:24], 16) % 5 == 0


def unit_filename(uid: str) -> str:
    """Имя файла единицы в папке исполнителя."""
    if "::" in uid:
        mod, fn = uid.split("::", 1)
        return mod[:-3].replace("/", ".") + "__" + fn + ".csv"
    if uid.startswith(("reports/", "publikaciya1/")):
        return uid.replace("/", "__") + ".csv"
    return uid + ".csv"                       # находка: «Н2.3-26.csv»


# ---------- функции ядра ----------
def core_files():
    out = []
    for f in sorted(glob.glob(str(ROOT / "nk" / "**" / "*.py"), recursive=True)):
        rel = Path(f).relative_to(ROOT).as_posix()
        if rel.startswith(EXCLUDE) or "/__pycache__/" in rel:
            continue
        out.append(rel)
    return out


def core_functions():
    """{«модуль::функция»: (файл, узел AST)}: функции верхнего уровня и методы классов (Класс.метод).
    Вложенные функции (внутри других функций) единицами не являются: снаружи их не вызвать, их проверяет карточка внешней."""
    out = {}
    for rel in core_files():
        try:
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out[f"{rel}::{n.name}"] = (rel, n)
            elif isinstance(n, ast.ClassDef):
                for m in n.body:
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        out[f"{rel}::{n.name}.{m.name}"] = (rel, m)
    return out


NORM_RE = re.compile(
    r"(НК|Соцкодекс[а-я]*|СК|Социальн\w+ кодекс\w*|закон\w* об ОСМС|ОСМС)\s+ст\.\s*(\d+(?:-\d+)?)"
    r"(?:\s*п\.\s*(\d+(?:-\d+)?))?(?:\s*пп\.\s*(\d+(?:-\d+)?)\))?")


def act_of(word: str) -> str:
    w = word.lower()
    if w.startswith(("соц", "ск")):
        return "СК"
    if "осмс" in w:
        return "ОСМС"
    return "НК"


def norms_in_text(text: str):
    """[(акт, статья, пункт, подпункт)] по ссылкам вида «НК ст. 258 п. 2 пп. 1)»."""
    res = []
    for m in NORM_RE.finditer(text or ""):
        t = (act_of(m.group(1)), m.group(2), m.group(3) or "", m.group(4) or "")
        if t not in res:
            res.append(t)
    return res


def fmt_norm(t) -> str:
    act, st, p, pp = t
    s = f"{act} ст. {st}"
    if p:
        s += f" п. {p}"
    if pp:
        s += f" пп. {pp})"
    return s


def registry_index():
    """{(файл, имя): [(реестр:строка, (НК, ст, п, пп))]} по столбцу «где» docs/pokrytie.csv и docs/v2/pokrytie.csv."""
    idx = {}
    for reg in ("docs/pokrytie.csv", "docs/v2/pokrytie.csv"):
        p = ROOT / reg
        if not p.exists():
            continue
        with open(p, encoding="utf-8", newline="") as fh:
            rd = csv.DictReader(fh)
            for r in rd:
                where = r.get("где") or ""
                files = re.findall(r"nk/[\w/]+\.py", where)
                if not files:
                    continue
                names = set(re.findall(r"[A-Za-z_][A-Za-z_0-9.]{2,}", where))
                for f in files:
                    for nm in names:
                        idx.setdefault((f, nm), []).append(
                            (f"{reg}:{rd.line_num}", ("НК", r.get("статья", ""), r.get("пункт", ""), r.get("подпункт", "").rstrip(")"))))
    return idx


def function_norms(uid: str, node, reg_idx):
    """Нормы функции: из докстринга и из строк реестров покрытия, где она названа в «где»."""
    rel, name = uid.split("::", 1)
    doc = ast.get_docstring(node) or ""
    from_doc = [fmt_norm(t) for t in norms_bare(doc)]
    from_reg = []
    for key in {name, name.split(".")[-1]}:
        for line, t in reg_idx.get((rel, key), []):
            s = f"{fmt_norm(t)} ({line})"
            if s not in from_reg:
                from_reg.append(s)
    return from_doc, from_reg


# ---------- находки ----------
FINDING_ID = re.compile(r"(Н\d*(?:\.\d+)*(?:-[0-9A-Za-zА-Яа-яЁё]+)+)")   # как tools/make_karta.py


@functools.lru_cache(maxsize=None)
def _findings_cached(with_snyatye):
    return tuple(_findings(with_snyatye))


def findings(with_snyatye=False):
    """Действующие находки публикации 1 (кеш на процесс): см. _findings."""
    return list(_findings_cached(bool(with_snyatye)))


def _findings(with_snyatye=False):
    """[(номер, реестр, строка заголовка, текст блока)] действующих находок публикации 1 (признак снятия: nahodki_status.is_snyata)."""
    from nk.analysis.nahodki_status import is_snyata
    out = []
    for path in FINDING_FILES:
        lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
        starts = [i for i, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
        for a, b in zip(starts, starts[1:]):
            head = lines[a][3:]
            m = FINDING_ID.match(head)
            if not m or (not with_snyatye and is_snyata(head)):
                continue
            out.append((m.group(1), path, a + 1, "\n".join(lines[a:b])))
    return out


def certificates():
    """{номер находки: файл сертификата} из docs/v3/sertifikaty_spisok.csv (только существующие файлы)."""
    out = {}
    p = ROOT / "docs/v3/sertifikaty_spisok.csv"
    for r in csv.DictReader(open(p, encoding="utf-8")):
        f = (r.get("файл сертификата") or "").strip()
        if f and (ROOT / f).exists():
            out[r["находка"].strip()] = f
    return out


def lean_kod(text: str) -> str:
    """Код файла Lean без комментариев (/- ... -/, -- ...) и строковых литералов: в нём ищутся числа «по сертификату»."""
    t = re.sub(r"/-.*?-/", " ", text, flags=re.S)
    t = re.sub(r"--[^\n]*", " ", t)
    t = re.sub(r'"(?:[^"\\]|\\.)*"', " ", t)
    return t.replace("_", "") + " "


def digits_in(text: str):
    """Все числа текста без разрядных пробелов: «1 398 665» -> 1398665; десятичная запятая -> точка."""
    t = text.replace(" ", " ").replace(" ", " ")
    out = set()
    for m in re.finditer(r"\d{1,3}(?:[ ]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?", t):
        s = m.group(0).replace(" ", "").replace(",", ".")
        try:
            out.add(float(s))
        except ValueError:
            pass
    return out


# ---------- файлы единиц ----------
def read_unit_file(path: Path):
    """(шапка {ключ: [значения]}, строки CSV как dict, номер первой строки данных)."""
    text = Path(path).read_text(encoding="utf-8")
    head, body = {}, []
    lines = text.splitlines()
    i = 0
    while i < len(lines) and (lines[i].startswith("#") or not lines[i].strip()):
        s = lines[i].lstrip("#").strip()
        if ":" in s:
            k, v = s.split(":", 1)
            head.setdefault(k.strip(), []).append(v.strip())
        i += 1
    rows = list(csv.DictReader(io.StringIO("\n".join(lines[i:]) + "\n")))
    return head, rows, i + 2


def check_chislo_poley(path: Path):
    """Ошибка на каждую строку данных, где полей не столько, сколько в заголовке CSV (запятая в тексте без кавычек режет
    поле на куски, и DictReader молча теряет хвост). Номер строки: строка файла, с которой начинается запись."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines) and (lines[i].startswith("#") or not lines[i].strip()):
        i += 1
    rd = csv.reader(io.StringIO("\n".join(lines[i:]) + "\n"))
    errs, hdr, start = [], None, 1
    for row in rd:
        nomer, start = i + start, rd.line_num + 1
        if hdr is None:
            hdr = row
            continue
        if row and len(row) != len(hdr):
            errs.append(f"строка {nomer}: полей {len(row)}, должно быть {len(hdr)}: поле с запятой возьми в двойные кавычки")
    return errs


def write_unit_file(path: Path, head: list, cols: list, rows: list):
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    for k, v in head:
        buf.write(f"# {k}: {v}\n")
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})
    path.write_text(buf.getvalue(), encoding="utf-8")


# ---------- исполнение вызовов ----------
SAFE_BUILTINS = {k: getattr(builtins, k) for k in (
    "abs", "all", "any", "bool", "dict", "divmod", "enumerate", "float", "frozenset", "int", "len", "list", "max", "min",
    "range", "round", "set", "sorted", "str", "sum", "tuple", "zip", "None", "True", "False", "isinstance", "getattr",
    "hasattr", "map", "filter", "reversed", "Exception", "ValueError", "TypeError", "KeyError")}


class _NkProxy:
    """Объект «nk» в пространстве вызова: nk.kpn.deduct_general.general_deduction импортирует модуль при обращении."""

    def __init__(self, name="nk"):
        self._name = name

    def __getattr__(self, attr):
        full = f"{self._name}.{attr}"
        mod = importlib.import_module(self._name)
        if hasattr(mod, attr):
            val = getattr(mod, attr)
            if isinstance(val, type(sys)):
                return _NkProxy(full)
            return val
        try:
            importlib.import_module(full)
            return _NkProxy(full)
        except ModuleNotFoundError:
            raise AttributeError(f"в {self._name} нет {attr}")


def namespace(uid: str | None = None):
    """Ограниченное пространство имён вызова: nk (ленивый импорт), f (функция единицы), yavno (обёртка явных фактов),
    date, Decimal, Fraction, math. Больше ничего: open, import, exec недоступны."""
    import pereprogon_yavno  # noqa: E402
    ns = {"__builtins__": SAFE_BUILTINS, "nk": _NkProxy(), "yavno": pereprogon_yavno.yavno, "date": datetime.date,
          "Decimal": decimal.Decimal, "Fraction": fractions.Fraction, "math": math}
    if uid and "::" in uid:
        ns["f"] = resolve(uid)
    return ns


def resolve(uid: str):
    rel, name = uid.split("::", 1)
    mod = importlib.import_module(rel[:-3].replace("/", "."))
    obj = mod
    for part in name.split("."):
        obj = getattr(obj, part)
    return obj


def run_call(expr: str, uid: str | None = None):
    """Исполнить строку вызова. Ошибка вызова не глотается: исключение уходит наверх с текстом вызова."""
    if not expr.strip():
        raise ValueError("вызов пуст")
    if re.search(r"__|\bimport\b|\bopen\b|\bexec\b|\beval\b|\blambda\b", expr):
        raise ValueError(f"в вызове запрещённое слово (__, import, open, exec, eval, lambda): {expr}")
    try:
        return eval(compile(expr, "<вызов>", "eval"), namespace(uid))
    except Exception as e:
        raise type(e)(f"{e} | вызов: {expr}") from e


class Isklyuchenie:
    """Ожидаемое «исключение: ValueError»: вызов должен упасть с этим исключением (функция отвергает значение)."""

    def __init__(self, name):
        self.name = name

    def __eq__(self, other):
        return isinstance(other, Isklyuchenie) and other.name == self.name

    def __repr__(self):
        return f"исключение: {self.name}"


def run_call_exp(expr: str, uid, exp, f=None):
    """Вызов с учётом ожидаемого «исключение: X»: упал с X -> Isklyuchenie(X); другое падение уходит наверх."""
    if isinstance(exp, Isklyuchenie):
        try:
            return run_call(expr, uid) if f is None else eval(compile(expr, "<вызов>", "eval"), dict(namespace(uid), f=f))
        except Exception as e:
            if type(e).__name__ == exp.name or any(c.__name__ == exp.name for c in type(e).__mro__):
                return Isklyuchenie(exp.name)
            raise
    return run_call(expr, uid)


def parse_expected(s: str, uid: str | None = None):
    """Ожидаемое значение: литерал Python (число, строка в кавычках, True, None, кортеж, словарь), выражение (12_975*5/31)
    или «исключение: ValueError» (вызов должен упасть с этим исключением)."""
    s = s.strip()
    if not s:
        raise ValueError("ожидаемое пусто")
    m = re.fullmatch(r"исключение:\s*([A-Za-z]\w*)", s)
    if m:
        return Isklyuchenie(m.group(1))
    try:
        return ast.literal_eval(s)
    except (ValueError, SyntaxError):
        return run_call(s, uid)


def same_tochnost(res, exp, zapis: str) -> bool:
    """Как same, но число записи без дробной части (9 002) равно расчёту 9 002,4: сравнение с точностью записи (до половины
    последнего разряда записи), без round в вызове."""
    if same(res, exp):
        return True
    if isinstance(res, (int, float)) and not isinstance(res, bool) and isinstance(exp, (int, float)) and not isinstance(exp, bool):
        m = re.search(r"[.,](\d+)\s*$", (zapis or "").strip())
        k = len(m.group(1)) if m else 0
        return abs(float(res) - float(exp)) <= 0.5 * 10 ** (-k) + 1e-9
    return False


def same(a, b) -> bool:
    """Равенство результата и ожидаемого: числа с точностью до копейки (0,005), остальное через ==."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float, decimal.Decimal, fractions.Fraction)) and isinstance(b, (int, float, decimal.Decimal, fractions.Fraction)):
        return math.isclose(float(a), float(b), rel_tol=0, abs_tol=0.005)
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return a == b


def unit_files(kind=None):
    """Все файлы единиц в папках исполнителей docs/v5/pereprogon/<число>/ и в образце obrazec/.
    kind: 'kartochka' (имя с «__» и не отчёт), 'nahodka' (имя начинается с «Н»), 'otchet' (reports__, publikaciya1__)."""
    out = []
    if not PP.exists():
        return out
    for d in sorted(PP.iterdir()):
        if not d.is_dir() or not (d.name.isdigit() or d.name == "obrazec"):
            continue
        for f in sorted(d.glob("*.csv")):
            k = ("otchet" if f.name.startswith(("reports__", "publikaciya1__")) else
                 "nahodka" if f.name.startswith("Н") else "kartochka" if "__" in f.name else "?")
            if kind is None or k == kind:
                out.append(f)
    return out


# ---------- строки sources по норме ----------
ACT_DIR = {"НК": "sources/nk", "СК": "sources/social", "ОСМС": "sources/osms"}
PUNKT_RE = re.compile(r"^(\d+(?:-\d+)?)\.\s")


def article_file(act: str, st: str):
    base = re.match(r"\d+", st).group(0)
    p = f"{ACT_DIR.get(act, 'sources/nk')}/st_{int(base):04d}.txt"
    return p if (ROOT / p).exists() else None


HVOST_RE = re.compile(r"^\s*(Примечание ИЗПИ|Сноска|Параграф \d|Глава \d|РАЗДЕЛ \d|Раздел \d)")


def posledniaya_stroka(lines):
    """Номер последней строки текста статьи: без пустых строк, примечаний ИЗПИ (и их текста) и заголовка следующего параграфа,
    главы, раздела в конце файла."""
    n = len(lines)
    for i, l in enumerate(lines):
        if i > 0 and re.match(r"^\s*(Примечание ИЗПИ|Сноска)", l):
            n = i
            break
    while n > 1 and (not lines[n - 1].strip() or HVOST_RE.match(lines[n - 1])):
        n -= 1
    return n


def punkt_lines(act: str, st: str, p: str):
    """(файл, [(что, начало, конец)]): вводная часть и все части пункта p, последняя часть статьи. Без пункта: вся статья."""
    f = article_file(act, st)
    if not f:
        return None, []
    lines = (ROOT / f).read_text(encoding="utf-8").splitlines()
    n = posledniaya_stroka(lines)
    marks = [(i + 1, PUNKT_RE.match(l).group(1)) for i, l in enumerate(lines) if PUNKT_RE.match(l)]
    out = []
    if p and any(k == p for _, k in marks):
        for j, (ln, k) in enumerate(marks):
            if k == p:
                end = marks[j + 1][0] - 1 if j + 1 < len(marks) else n
                out.append(("вводная часть пункта", ln, ln))
                if end > ln:
                    out.append(("все части пункта", ln + 1, end))
                break
    else:
        out.append(("вся статья" if not p else f"пункт {p} не найден: вся статья", 2 if n > 1 else 1, n))
    if not out or out[-1][2] != n:
        out.append(("последняя часть статьи", n, n))
    return f, out


def punkt_text(act, st, p):
    f, parts = punkt_lines(act, st, p)
    if not f:
        return ""
    lines = (ROOT / f).read_text(encoding="utf-8").splitlines()
    a = min(x[1] for x in parts if x[0] != "последняя часть статьи") if any(x[0] != "последняя часть статьи" for x in parts) else parts[0][1]
    b = max(x[2] for x in parts if x[0] != "последняя часть статьи") if any(x[0] != "последняя часть статьи" for x in parts) else parts[0][2]
    return " ".join(lines[a - 1:b])


def kk_punkt_text(st: str, p: str) -> str:
    """Текст пункта на государственном языке (sources/nk2025_kaz.txt, разбор tools/rus_kaz_mech.py); только НК."""
    try:
        import rus_kaz_mech as rk
    except Exception:
        return ""
    base = int(re.match(r"\d+", st).group(0))
    lines = rk.kk_articles().get(base, [])
    if not lines:
        return ""
    if not p:
        return " ".join(lines[1:])
    parts = rk.split(lines)
    return " ".join(v for k, v in parts.items() if k == p or k.startswith(p + "."))


# Слова-маркеры условий (раздел 8.4 и О-1 п. 4). Казахские соответствия подобраны по текстам sources/nk2025_kaz.txt
# (число вхождений во всём тексте проверено при составлении списка); соответствие приблизительное, это подсказка, не проверка.
MARKERY = [
    ("при условии", "шартымен"),
    ("если", "егер"),
    ("за исключением", "қоспағанда"),
    ("кроме", ""),
    ("не применяется", "қолданылмайды"),
    ("не распространяется", "қолданылмайды"),
    ("при наличии", "болған кезде"),
    ("в случаях", "жағдайларда"),
    ("в случае", "жағдайда"),
    ("вправе", "құқылы"),
    ("не более", "аспайтын"),
    ("не менее", "кем емес"),
    ("в течение", "ішінде"),
    ("не позднее", "кешіктірмей"),
    ("до 1 января", "1 қаңтарға дейін"),
    ("в пределах", "шегінде"),
    ("при соблюдении", "сақталған"),
]


def markery(ru: str, kk: str):
    ru_l, kk_l = ru.lower(), kk.lower()
    res = []
    for r, k in MARKERY:
        a = len(re.findall(r"(?<![а-яё])" + re.escape(r) + r"(?![а-яё])", ru_l))
        b = len(re.findall(r"(?<!\w)" + re.escape(k), kk_l)) if (kk_l and k) else 0
        if a or b:
            res.append((r, a, k or "-", b))
    return res


# ---------- проверки файлов ----------
def _call(expr, uid, errs, where, exp=None):
    try:
        return True, run_call_exp(expr, uid, exp)
    except Exception as e:
        errs.append(f"{where}: вызов упал: {type(e).__name__}: {e}")
        return False, None


def check_prochitano(head, errs):
    for v in head.get("прочитано", []):
        ref = v.split(" ", 1)[0].rstrip(":")
        try:
            path, a, b = parse_sources_ref(ref)
        except ValueError as e:
            errs.append(f"шапка «прочитано»: {e}")
            continue
        p = ROOT / path
        if not p.exists() or b > len(p.read_text(encoding="utf-8").splitlines()):
            errs.append(f"шапка «прочитано»: нет строк {ref}")


def check_mutanty(uid, head, rows, errs, info):
    """Изменение 1 версии 2: мутанты функции (tools/pereprogon_mutanty.py). Ошибка: убито меньше 80 % мутантов (без
    оправданных строкой «# мутант выжил: ...») или выжил мутант сравнения (граница предела или срока не проверена)."""
    import pereprogon_mutanty as M
    itogi = [(r.get("итог") or "").strip() for r in rows]
    if itogi and all(i.startswith(("служебная", "без вызова")) for i in itogi):
        info.append("мутанты: пропуск (в карточке нет строк с вызовами)")
        return None
    res = M.prigon(uid, rows, head)
    if res["propusk"]:
        info.append("мутанты: " + res["propusk"])
        return res
    surv = res["vyzhili"]
    msg = (f"мутанты: убито {res['ubito']} из {res['vsego'] - res['opravdano']} ({res['dolya']:.0%}, порог {M.POROG:.0%}"
           + (f"; оправдано строкой «# мутант выжил» {res['opravdano']}" if res["opravdano"] else "") + f"; {res['sekund']} с)")
    spisok = "; ".join(f"{n} в {w}" for n, w in surv[:12]) + (f"; ещё {len(surv) - 12}" if len(surv) > 12 else "")
    if res["dolya"] < M.POROG:
        errs.append(f"{msg}. Выжили: {spisok}. Добавь строку карточки, на которой мутант даёт другое значение, или строку "
                    "шапки «# мутант выжил: <номер>: <почему равнозначен>»")
    else:
        cmp_surv = [(n, w) for n, w in surv if re.search(r" (<=?|>=?|==|!=|and|or) на ", n)]
        if cmp_surv:
            errs.append(f"{msg}, но выжил мутант сравнения или связки and/or (граница предела, срока, перечня или сочетание условий "
                        "не проверены; для and/or нужна строка, где выполнено одно условие из двух): "
                        + "; ".join(f"{n} в {w}" for n, w in cmp_surv)
                        + ". Добавь строку со значением на самой границе (ровно предел) или «# мутант выжил: <номер>: <почему>»")
        info.append(msg + (f"; выжили: {spisok}" if surv else ""))
    return res


PORYADOK_ITOGA = ("расхождение", "не закодировано", "развилка", "совпало")


def itog_kartochki(rows) -> str:
    """Общий итог карточки: худший итог строк в порядке расхождение, не закодировано, развилка, совпало (строки «на вызывающем»,
    «без вызова», «служебная» не влияют; только они: «служебная» или итог первой строки)."""
    itogi = [(r.get("итог") or "").strip() for r in rows]
    for x in PORYADOK_ITOGA:
        if x in itogi:
            return x
    return itogi[0].split(":")[0] if itogi else ""


def check_kartochka(path, info=None, mutanty=True):
    """Список ошибок карточки функции (пустой: карточка проходит). info: список для пометок (доля мутантов, пропуски)."""
    errs = []
    info = [] if info is None else info
    head, rows, first = read_unit_file(path)
    uid = (head.get("единица") or [""])[0]
    if "::" not in uid:
        return [f"в шапке нет строки «# единица: модуль::функция»"]
    if Path(path).name != unit_filename(uid):
        errs.append(f"имя файла {Path(path).name} не равно {unit_filename(uid)}")
    try:
        resolve(uid)
    except Exception as e:
        return errs + [f"функция {uid} не найдена: {e}"]
    sl_only = bool(rows) and all((r.get("итог") or "").strip().startswith("служебная") for r in rows)
    if not head.get("прочитано"):
        errs.append("в шапке нет ни одной строки «# прочитано: sources/...:строки (что)»")
    if sl_only and all(v.startswith("нет:") for v in head.get("прочитано", [])):
        pass
    else:
        check_prochitano(head, errs)
    if not rows:
        errs.append("в карточке нет ни одной строки условия")
    errs += check_chislo_poley(path)
    missing = [c for c in KARTOCHKA_COLS if rows and c not in rows[0]]
    if missing:
        return errs + [f"нет столбцов: {', '.join(missing)}"]
    for i, r in enumerate(rows):
        w = f"строка {first + i}"
        itog = (r["итог"] or "").strip()
        if not kartochka_itog_ok(itog):
            errs.append(f"{w}: итог «{itog}» вне списка: {', '.join(ITOG_KARTOCHKA)} (для трёх последних: «итог: кто/причина»)")
            continue
        if itog.startswith("служебная"):
            if not (r["примечание"] or "").strip():
                errs.append(f"{w}: «служебная» без примечания")
            continue
        if not (r["норма"] or "").strip():
            errs.append(f"{w}: норма пуста")
        if (r["вид условия"] or "").strip() not in VID_USLOVIYA:
            errs.append(f"{w}: вид условия «{r['вид условия']}» вне списка {', '.join(VID_USLOVIYA)}")
        try:
            e = quote_in_sources(r["цитата"] or "", r["sources"] or "")
        except ValueError as ex:
            e = str(ex)
        if e:
            errs.append(f"{w}: {e}")
        if itog != "совпало" and not (r["примечание"] or "").strip():
            errs.append(f"{w}: итог «{itog}» без примечания")
        if itog.startswith("без вызова"):
            continue
        try:
            exp1 = parse_expected(r["ожидаемое выполнено"], uid)
            exp2 = parse_expected(r["ожидаемое не выполнено"], uid)
        except Exception as ex:
            errs.append(f"{w}: ожидаемое не читается: {ex}")
            continue
        ok1, res1 = _call(r["вызов выполнено"], uid, errs, w + " (выполнено)", exp1)
        ok2, res2 = _call(r["вызов не выполнено"], uid, errs, w + " (не выполнено)", exp2)
        if not (ok1 and ok2):
            continue
        m1, m2 = same(res1, exp1), same(res2, exp2)
        if itog == "совпало":
            if not m1:
                errs.append(f"{w}: «совпало», но вызов «выполнено» дал {res1!r}, ожидалось {exp1!r}")
            if not m2:
                errs.append(f"{w}: «совпало», но вызов «не выполнено» дал {res2!r}, ожидалось {exp2!r}")
            if m1 and m2 and same(res1, res2):
                errs.append(f"{w}: «совпало», но оба вызова дали {res1!r}: условие на результат не влияет")
        elif itog in ("расхождение", "не закодировано") or itog.startswith("на вызывающем"):
            srok_v_primechanii = (itog == "не закодировано" and (r["вид условия"] or "").strip() == "срок"
                                  and re.search(r"ожидаемое:\s*\S", r["примечание"] or ""))
            if m1 and m2 and not srok_v_primechanii:
                errs.append(f"{w}: итог «{itog}», но оба вызова дали ожидаемое: расхождение вызовом не воспроизводится (срок у "
                            "функции, которая возвращает только суммы: вид условия «срок», в примечании «ожидаемое: <срок по норме>»)")
        if itog.startswith("на вызывающем"):
            who = itog.split(":", 1)[1].strip()
            if "::" in who:
                try:
                    resolve(who.split()[0])
                except Exception:
                    errs.append(f"{w}: вызывающий {who} не найден")
    if rows and not missing:
        import pereprogon_mutanty as M
        try:
            node = M._uzel(uid)[3]
        except Exception as e:
            node = None
            errs.append(f"исходный код функции {uid} не найден: {e}")
        if node is not None:
            check_sluzhebnaya(uid, node, getattr(M._uzel(uid)[0], "__doc__", "") or "", rows, errs, ne_usloviya(head))
            check_pokrytie_parametrov(uid, node, head, rows, errs)
            have = prochitano_po_failam(head.get("прочитано", []))
            check_chtenie(normy_kartochki(uid, node, rows), have, errs, citaty=[r.get("sources") or "" for r in rows])
            check_podpunkty(normy_kartochki(uid, node, rows), head, rows, errs)
    if rows and not missing:
        obshchii = itog_kartochki(rows)
        dan = (head.get("итог") or [""])[0].strip()
        if dan and dan.split(":")[0].strip() != obshchii:
            errs.append(f"«# итог: {dan}» не равен общему итогу карточки «{obshchii}» (худший итог строк: расхождение, не закодировано, "
                        "развилка, совпало)")
        info.append(f"итог карточки: {obshchii}")
    if mutanty and rows and not missing:
        check_mutanty(uid, head, rows, errs, info)
    return errs


OBNOVLENIE_PREFIX = "Обновление (перепроверка "


def bez_obnovlenii(record: str) -> str:
    """Текст записи без абзацев «Обновление (перепроверка ДД.ММ.ГГГГ, docs/v5/pereprogon/...)»: эти абзацы вставлены в реестры
    после перепрогона (tools/vstavit_obnovleniya.py, 10.12.2026) и пересказывают итог самого файла находки, поэтому правила,
    которые требуют строк по утверждениям записи (поиск, переходные, варианты, чтение норм, сравнение), к ним не применяются."""
    return "\n".join(ln for ln in record.split("\n") if not ln.startswith(OBNOVLENIE_PREFIX))


@functools.lru_cache(maxsize=None)
def _git_show(commit: str, path: str):
    """Текст файла на коммите (None, если коммита или файла нет)."""
    import subprocess
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


@functools.lru_cache(maxsize=None)
def _kommit_est(commit: str) -> bool:
    import subprocess
    return subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True).returncode == 0


def zapis_na_kommite(commit: str, reestr: str, num: str):
    """Текст записи num реестра reestr на коммите commit ("" если нет)."""
    t = _git_show(commit, reestr)
    if not t:
        return ""
    lines = t.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("## ") and (m := FINDING_ID.match(ln[3:])) and m.group(1) == num:
            j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
            return "\n".join(lines[i:j])
    return ""


def check_nahodka(path):
    """Список ошибок файла находки или отчёта (пустой: проходит)."""
    errs = []
    head, rows, first = read_unit_file(path)
    num = (head.get("находка") or head.get("отчёт") or [""])[0]
    is_report = "отчёт" in head
    if not num:
        return ["в шапке нет строки «# находка: Н...» (или «# отчёт: путь»)"]
    if Path(path).name != unit_filename(num):
        errs.append(f"имя файла {Path(path).name} не равно {unit_filename(num)}")
    itog = (head.get("итог") or [""])[0]
    allowed = ITOG_OTCHET if is_report else ITOG_NAHODKA
    chast = bool(re.match(r"^опровергается частично:\s*\S", itog))
    if itog not in allowed and not chast:
        errs.append(f"итог «{itog}» вне списка: {', '.join(allowed)}, опровергается частично: <что опровергнуто>")
    if itog != "держится" and not (head.get("примечание") or [""])[0].strip():
        errs.append(f"итог «{itog}» без «# примечание: ...»")
    record = record_polnyi = ""
    if not is_report:
        fnd = {n: (f, ln, t) for n, f, ln, t in findings(with_snyatye=True)}
        if num not in fnd:
            return errs + [f"находки {num} нет в реестрах публикации 1"]
        record_polnyi = fnd[num][2]
        record = bez_obnovlenii(record_polnyi)
        reg = (head.get("реестр") or [""])[0]
        if reg != f"{fnd[num][0]}:{fnd[num][1]}":
            errs.append(f"«# реестр: {reg}» не равно {fnd[num][0]}:{fnd[num][1]}")
    body = re.sub(r"^\s*#+\s*[\w.\-]+\.?\s*", "", record, count=1)   # текст записи (и заголовок) без номера находки
    # числа «по записи» ищутся во всей записи, с абзацами «Обновление (перепроверка ...)»: после перепроверки тело записи и
    # заголовок исправлены, прежнее число записи остаётся названным в абзаце «Обновление»
    body_chisla = re.sub(r"^\s*#+\s*[\w.\-]+\.?\s*", "", record_polnyi, count=1) if not is_report else body
    cert = (head.get("сертификат") or [""])[0]
    cert_text, cert_full = "", ""
    if cert and cert != "нет":
        if not (ROOT / cert).exists():
            errs.append(f"нет файла сертификата {cert}")
        else:
            cert_full = (ROOT / cert).read_text(encoding="utf-8")
            cert_text = lean_kod(cert_full)
    # «# сверено на коммите: <хеш> (...)»: запись и сертификат исправлены по итогу этого файла после перепрогона; число «по записи»
    # или «по сертификату», которого в исправленном тексте уже нет, сверяется с текстом записи и кодом сертификата на этом коммите
    kommit = ((head.get("сверено на коммите") or [""])[0].split() or [""])[0]
    body_prezhde, cert_prezhde, cert_prezhde_full = "", "", ""
    if kommit:
        if not _kommit_est(kommit):
            errs.append(f"«# сверено на коммите: {kommit}»: коммита нет в репозитории")
        elif not is_report:
            body_prezhde = re.sub(r"^\s*#+\s*[\w.\-]+\.?\s*", "", zapis_na_kommite(kommit, fnd[num][0], num), count=1)
            if cert and cert != "нет":
                cert_prezhde_full = _git_show(kommit, cert) or ""
                cert_prezhde = lean_kod(cert_prezhde_full) if cert_prezhde_full else ""
    check_prochitano(head, errs)
    errs += check_chislo_poley(path)
    if rows and any(c not in rows[0] for c in NAHODKA_COLS):
        return errs + [f"нет столбцов: {', '.join(c for c in NAHODKA_COLS if c not in rows[0])}"]
    vids = [(r.get("вид") or "").strip() for r in rows]
    mism, soderzh, vesa, var_stroki = 0, 0, [], []
    for i, r in enumerate(rows):
        w = f"строка {first + i}"
        vid = vids[i]
        if vid not in NAHODKA_VID:
            errs.append(f"{w}: вид «{vid}» вне списка {', '.join(NAHODKA_VID)}")
            continue
        if vid in ("цитата", "условие", "вариант"):
            if vid == "вариант" and not (r["цитата"] or "").strip():
                errs.append(f"{w}: «вариант» без цитаты: слова нормы, из которых вариант следует, и «источник» sources/...:строка")
            try:
                e = quote_in_sources(r["цитата"] or "", r["источник"] or "")
            except ValueError as ex:
                e = str(ex)
            if e:
                errs.append(f"{w}: {e}")
        if vid == "вариант":
            mv = VARIANT_STROKA_RE.match((r["что"] or "").strip())
            if not mv:
                errs.append(f"{w}: «вариант»: столбец «что» = «<буква>; число записи: да|нет; выводится из текста: да | нет | "
                            f"только частично: <что>», дано {r['что']!r}")
            else:
                var_stroki.append((mv.group(1), mv.group(2), mv.group(3)))
            if not (r["примечание"] or "").strip():
                errs.append(f"{w}: «вариант» без примечания: рассуждение в одну-две фразы, как вариант следует (или не следует) из цитаты")
            continue
        if vid == "каз":
            q, src = (r["цитата"] or "").strip(), (r["источник"] or "").strip()
            if q.startswith("нет файла:") and not src:
                pass
            elif not re.match(r"sources/\w+_kaz\.txt:", src):
                errs.append(f"{w}: «каз»: источник должен быть казахский файл sources/nk2025_kaz.txt (social_kaz.txt, osms_kaz.txt):строка, дано {src!r}")
            else:
                e = quote_in_sources(q, src)
                if e:
                    errs.append(f"{w}: «каз»: {e}")
        elif vid == "прочитано":
            try:
                parse_sources_ref(r["источник"] or "")
            except ValueError as ex:
                errs.append(f"{w}: {ex}")
        elif vid == "поиск":
            import pereprogon_poisk as ps
            ru, _, kk = (r["что"] or "").partition("|")
            if not ru.strip() or not kk.strip():
                errs.append(f"{w}: поиск «{r['что']}»: нужны обе основы, русская и казахская («основа | негіз»); пустая сторона не ищет ничего")
            try:
                fresh = ps.stroka(r["что"])
            except Exception as ex:
                errs.append(f"{w}: поиск «{r['что']}» не выполняется: {ex}")
                continue
            if norm(fresh) != norm(r["примечание"] or ""):
                errs.append(f"{w}: протокол поиска «{r['что']}» не равен выдаче tools/pereprogon_poisk.py: {fresh}")
        elif vid == "условие":
            what = (r["что"] or "").strip()
            m = re.match(r"^названо в записи:\s*(да|нет)\b", what)
            if not m:
                errs.append(f"{w}: «условие»: столбец «что» начинается с «названо в записи: да» или «названо в записи: нет»")
                continue
            mv = re.search(r"вес:\s*(" + "|".join(VES) + r")\b", what)
            if not mv:
                errs.append(f"{w}: «условие»: в столбце «что» нет признака «вес: меняет вывод | меняет число | общее условие» "
                            "(меняет вывод: при перевёрнутом условии утверждение находки неверно или меняет знак; меняет число: "
                            "вывод тот же, число примера другое; общее условие: условие применимости нормы, которое пример подразумевает)")
                continue
            ves = mv.group(1)
            vesa.append((ves, m.group(1)))
            expr = (r["вызов"] or "").strip()
            if ves == "меняет вывод":
                if not (r["примечание"] or "").strip():
                    errs.append(f"{w}: вес «меняет вывод» без примечания: одной фразой, какое утверждение записи и как меняется")
                if expr.startswith("вне ядра") and not (r["цитата"] or "").strip():
                    errs.append(f"{w}: вес «меняет вывод» вне ядра без цитаты нормы, которая это показывает")
            if expr.startswith("вне ядра"):
                continue
            if "yavno(" not in expr:
                errs.append(f"{w}: «условие»: вызов с перевёрнутым условием через yavno(nk.<модуль>.<функция>, ...) "
                            "или «вне ядра: <расчёт>», если параметра для условия в ядре нет")
                continue
            s_ = (r["по записи"] or "").strip()
            try:
                exp = parse_expected(s_) if s_ else None
            except Exception as ex:
                errs.append(f"{w}: «по записи» не читается: {ex}")
                continue
            ok, res = _call(expr, None, errs, w, exp)
            if ok and ves == "меняет вывод" and exp is not None and not isinstance(exp, Isklyuchenie) and same(res, exp) \
                    and not (r["цитата"] or "").strip():
                errs.append(f"{w}: вес «меняет вывод», но вызов с перевёрнутым условием дал то же число записи {res!r} и цитаты нет: "
                            "покажи изменение вызовом или цитатой")
        elif vid == "число":
            expr = (r["вызов"] or "").strip()
            if expr.startswith("вне ядра"):
                continue
            if expr.startswith("константа:"):
                name = expr.split(":", 1)[1].strip()
                if not re.fullmatch(r"nk(\.\w+)+", name):
                    errs.append(f"{w}: «константа: nk.<модуль>.<ИМЯ>», дано {name!r}")
                    continue
                ok, res = _call(name, None, errs, w)
                if not ok:
                    continue
            else:
                direct = re.findall(r"\bnk(?:\.\w+)+\s*\(", expr)
                if "yavno(" not in expr or direct:
                    errs.append(f"{w}: вызов не через обёртку: функция ядра вызывается только как yavno(nk.<модуль>.<функция>, ...), "
                                f"объект ядра как yavno(nk.<модуль>.<Класс>, поле=значение, ...), константа ядра как «константа: nk.<модуль>.<ИМЯ>»"
                                + (f"; прямой вызов: {direct[0]}" if direct else ""))
                    continue
                ok, res = _call(expr, None, errs, w)
                if not ok:
                    continue
                if soderzhatelnyi(expr, res):
                    soderzh += 1
            for col, src_text, src_name in (("по записи", body_chisla, "записи находки"), ("по сертификату", cert_text, "числовых литералах кода сертификата (не в комментариях)"), ("по отчёту", None, "")):
                s = (r[col] or "").strip()
                if not s:
                    continue
                try:
                    exp = parse_expected(s.split(" ", 1)[0] if col == "по отчёту" else s)
                except Exception as ex:
                    errs.append(f"{w}: «{col}» не читается: {ex}")
                    continue
                if col == "по сертификату" and (float(exp) == 0 or float(exp) != int(float(exp))):
                    src_text = cert_full          # дробь (0,1) и ноль в Lean записываются не литералом: сверка по всему файлу
                if src_text and float(exp) not in digits_in(src_text):
                    slova = re.findall(r"«([^»]+)»", r["примечание"] or "")
                    prezhde = {"по записи": body_prezhde, "по сертификату": cert_prezhde if src_text is cert_text else cert_prezhde_full}[col]
                    if prezhde and float(exp) in digits_in(prezhde):
                        pass                      # число было в записи (сертификате) на коммите «# сверено на коммите»
                    elif not (col == "по записи" and slova and all(norm(x) in norm(body_chisla) for x in slova)):
                        errs.append(f"{w}: числа {s} нет в {src_name}" + (" (число словами: слова записи в «кавычках» в примечании)" if col == "по записи" else ""))
                if col == "по отчёту" and " " in s:
                    ref = s.split(" ", 1)[1].strip()
                    m = re.fullmatch(r"([\w./\-]+):(\d+)", ref)
                    if not m or not (ROOT / m.group(1)).exists():
                        errs.append(f"{w}: «по отчёту»: после числа должно стоять «файл:строка», дано {ref!r}")
                    else:
                        line = (ROOT / m.group(1)).read_text(encoding="utf-8").splitlines()[int(m.group(2)) - 1]
                        if float(exp) not in digits_in(line):
                            errs.append(f"{w}: числа {exp} нет в {ref}")
                if col in ("по записи", "по сертификату") and not same_tochnost(res, exp, s):
                    mism += 1
                if itog == "держится" and not same_tochnost(res, exp, s):
                    errs.append(f"{w}: итог «держится», но вызов дал {res!r}, {col} {exp!r}")
    if itog == "без числа: только текст":
        if "цитата" not in vids:
            errs.append("итог «без числа: только текст», но нет ни одной строки «цитата»")
    elif "число" not in vids and not is_report:
        errs.append(f"итог «{itog}», но нет ни одной строки «число»")
    if itog == "держится" and not soderzh:
        errs.append("итог «держится», но нет ни одной содержательной строки «число»: вызов yavno(nk.<модуль>.<функция>, ...), "
                    "результат которого зависит от вызова ядра (не засчитываются: «вне ядра», «константа», разность вызова с самим "
                    "собой, умножение на булево, «... and/or константа», тернарный оператор с константой)")
    if (itog.startswith("опровергается")) and "цитата" not in vids:
        errs.append(f"итог «{itog}», но нет строки «цитата» с опровергающей нормой")
    if "число" in vids and "прочитано" not in vids:
        errs.append("есть «число», но нет ни одной строки «прочитано» (О-2: список прочитанных мест)")
    if not is_report:
        if "каз" not in vids:
            errs.append("нет строки «каз»: решающие слова нормы по-казахски из sources/nk2025_kaz.txt (Соцкодекс: social_kaz.txt, "
                        "ОСМС: osms_kaz.txt) с номером строки: «каз,<что>,,,,,sources/nk2025_kaz.txt:<строка>,<слова>,»")
        god = re.search(r"\b\d{1,2}\.\d{1,2}\.20\d\d\b|\b20[2-4]\d\b", body)
        if god and not head.get("переходные"):
            errs.append(f"в записи есть дата или год («{god.group(0)}»): строка шапки «# переходные: поиск «статьи N» по ст. 828-848: "
                        "K мест» (правило 2.2.4; норма не из НК: по заключительным положениям своего акта)")
        m = poisk_nuzhen(body, head)
        if m and "поиск" not in vids:
            errs.append(f"запись утверждает отсутствие нормы («{m}»), а строки «поиск» нет: "
                        "python3 tools/pereprogon_poisk.py \"<основа> | <негіз>\", прочитать каждое место; слово не об отсутствии "
                        f"нормы: строка шапки «# поиск не нужен: {m}: <почему>»")
        have = prochitano_po_failam(head.get("прочитано", []) + [r.get("источник") or "" for r, v in zip(rows, vids) if v == "прочитано"])
        check_chtenie(normy_zapisi(record), have, errs,
                      citaty=[r.get("источник") or "" for r, v in zip(rows, vids) if v in ("цитата", "условие")])
        # статьи вне «Норма:», на которых стоит пример (ставка, порог, вид дохода): статья из «источника» строк «число» и
        # «условие» читается целиком (версия 2.2)
        vne = []
        for r, v in zip(rows, vids):
            if v not in ("число", "условие"):
                continue
            try:
                f, _, _ = parse_sources_ref((r.get("источник") or "").strip().split(" ", 1)[0])
            except ValueError:
                continue
            if re.search(r"/st_\d+\.txt$", f) and f not in vne:
                vne.append(f)
        for f in vne:
            miss = nepokrytye(f, have.get(f, set()))
            if miss:
                errs.append(f"не прочитан целиком файл статьи {f} (источник строки «число» или «условие»: статья задаёт величину "
                            f"примера): нет строк {miss}")
        if EKONOM_RE.search(body) and not any(v == "число" and (r.get("что") or "").strip().startswith("сравнение:")
                                              for r, v in zip(rows, vids)):
            m = EKONOM_RE.search(body)
            errs.append(f"запись делает экономическое утверждение («{m.group(0)}»): нужна строка «число» с «что» = «сравнение: "
                        "<сторона 1> против <сторона 2>» и полной нагрузкой обеих сторон (все налоги и платежи примера)")
    vyvod_net = [1 for v, n in vesa if v == "меняет вывод" and n == "нет"]
    if vyvod_net and itog not in ("условие не названо", "вариант не выводится из текста") and not itog.startswith("опровергается"):
        errs.append("есть условие с весом «меняет вывод» и «названо в записи: нет»: итог может быть только «условие не названо» "
                    "(или «опровергается...», если условие опровергает запись)")
    if itog == "условие не названо" and not vyvod_net:
        errs.append("итог «условие не названо» без строки «условие» с весом «меняет вывод» и «названо в записи: нет»: условия с весом "
                    "«меняет число» и «общее условие» это уточнения, при совпавших числах итог «держится»")
    utoch = sum(1 for v, n in vesa if v in ("меняет число", "общее условие") and n == "нет")
    head_ut = (head.get("уточнений") or [""])[0].strip()
    if (utoch or head_ut) and head_ut != str(utoch):
        errs.append(f"строк «условие» с «названо в записи: нет» и весом «меняет число» или «общее условие» {utoch}: в шапке нужна "
                    f"строка «# уточнений: {utoch}»"
                    + (f" (дано {head_ut!r})" if head_ut else ""))
    if not is_report:
        nuzhny = varianty_zapisi(record)
        est = {b for b, _, _ in var_stroki}
        if nuzhny and not set(nuzhny) <= est:
            errs.append(f"запись называет варианты прочтения ({', '.join(nuzhny)}: «вариант», «прочтение» или номер развилки Р...): "
                        f"нужна строка «вариант» на каждый, нет {', '.join(b for b in nuzhny if b not in est)}")
    ne_vyv = [b for b, chislo, vyv in var_stroki if chislo == "да" and vyv == "нет"]
    if ne_vyv and itog != "вариант не выводится из текста" and not itog.startswith("опровергается"):
        errs.append(f"вариант {', '.join(ne_vyv)} с числом записи не выводится из текста: итог «вариант не выводится из текста»")
    if itog == "вариант не выводится из текста" and not ne_vyv:
        errs.append("итог «вариант не выводится из текста» без строки «вариант» с «число записи: да; выводится из текста: нет»")
    if itog == "число не воспроизводится" and not mism:
        errs.append("итог «число не воспроизводится», но каждый вызов дал число записи: расхождение не воспроизводится")
    return errs


EKONOM_RE = re.compile(r"стимул\w*|выгодне\w*|нагрузк\w* (?:ниже|выше|меньше|больше)|выигрыш\w*", re.I)


POISK_RE = re.compile(r"не определен|не назван|не установлен|нет срока|нет исключени|нигде не|не содерж|отсутств|нет правил|нет норм"
                      r"|не предусмотр|не урегулир|не охвач|не определя|не найден|исключени\w* .{0,20}нет|переходных положений нет"
                      r"|проверить, есть ли")


NORMA_SLOVA_RE = re.compile(r"кодекс|норм|стать|пункт|правил|\bст\.|\bп\.\s*\d")


def poisk_nuzhen(body: str, head: dict):
    """Слово-маркер отсутствия, стоящее в предложении о норме (кодекс, норма, статья, пункт, правило), для которого нет строки
    шапки «# поиск не нужен: <слово>: <почему>»; None, если поиск не обязателен."""
    ne_nado = [v.split(":", 1)[0].strip().lower() for v in head.get("поиск не нужен", []) if ":" in v and v.split(":", 1)[1].strip()]
    for pr in re.split(r"(?<=[.!?])\s+(?=[А-ЯA-Z«(])", body or ""):
        low = pr.lower()
        for m in POISK_RE.finditer(low):
            if NORMA_SLOVA_RE.search(low) and not any(x and (x in m.group(0) or m.group(0) in x) for x in ne_nado):
                return m.group(0)
    return None


def normy_zapisi(record: str):
    """Нормы из строк «Норма:» записи находки (голое «ст. N» после «НК ст.» относится к тому же акту)."""
    lines = [l for l in record.splitlines() if re.match(r"^\s*(\*\*)?Норм[аы]\b", l)] or record.splitlines()[:1]
    out = []
    for l in lines:
        for t in norms_bare(l):
            if t not in out:
                out.append(t)
    return out


def _vozmutit(v):
    import dataclasses
    if isinstance(v, bool):
        return not v
    if isinstance(v, (int, float, decimal.Decimal, fractions.Fraction)):
        return v + 1
    if isinstance(v, datetime.date):
        return v + datetime.timedelta(days=1)
    if isinstance(v, dict):
        return {k: _vozmutit(x) for k, x in v.items()}
    if isinstance(v, (tuple, list)):
        try:
            return type(v)(_vozmutit(x) for x in v)
        except TypeError:
            return v
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        try:
            return dataclasses.replace(v, **{f.name: _vozmutit(getattr(v, f.name)) for f in dataclasses.fields(v)
                                            if f.init and isinstance(getattr(v, f.name), (int, float, datetime.date))})
        except Exception:
            return v
    return v


def soderzhatelnyi(expr: str, res) -> bool:
    """Строка «число» содержательная: в ней yavno(nk.<...>, ...), и итог меняется, если сдвинуть результат одного вызова ядра
    (число +1, дата +1 день, булево наоборот; одинаковые по тексту вызовы сдвигаются вместе). Так не засчитываются X - X,
    X * False, «X and 5», «5 if X else 5»."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        return False
    groups = {}

    class _T(ast.NodeTransformer):
        def visit_Call(self, n):
            self.generic_visit(n)
            if isinstance(n.func, ast.Name) and n.func.id == "yavno" and n.args and ast.unparse(n.args[0]).startswith("nk."):
                gid = groups.setdefault(ast.unparse(n), len(groups))
                return ast.copy_location(ast.Call(ast.Name("_ya_", ast.Load()), [ast.Constant(gid)] + n.args, n.keywords), n)
            return n
    tree = ast.fix_missing_locations(_T().visit(tree))
    if not groups:
        return False
    import pereprogon_yavno
    code = compile(tree, "<вызов>", "eval")
    for target in range(len(groups)):
        ns = namespace(None)

        def ya(gid, func, *a, _t=target, **k):
            v = pereprogon_yavno.yavno(func, *a, **k)
            return _vozmutit(v) if gid == _t else v
        ns["_ya_"] = ya
        try:
            res2 = eval(code, ns)
        except Exception:
            return True
        if not same(res, res2):
            return True
    return False


BARE_RE = re.compile(r"(?:(НК|Соцкодекс[а-я]*|СК|Социальн\w+ кодекс\w*|закон\w* об ОСМС|ОСМС)\s+|(?<![\w.]))ст\.\s*(\d+(?:-\d+)?)"
                     r"(?:\s*п\.\s*(\d+(?:-\d+)?(?:\s*,\s*\d+(?:-\d+)?)*))?(?:\s*пп\.\s*(\d+(?:-\d+)?)\))?")


def norms_bare(text: str):
    """Как norms_in_text, но «ст. N» без названия акта относится к последнему названному акту (по умолчанию НК), и «п. 7, 8»
    даёт два пункта: «НК ст. 99 п. 4, ст. 101 п. 1» -> НК ст. 99 п. 4 и НК ст. 101 п. 1."""
    res, act = [], "НК"
    for m in BARE_RE.finditer(text or ""):
        if m.group(1):
            act = act_of(m.group(1))
        a_m = act
        posle = (text or "")[m.end():m.end() + 60]
        if not m.group(1):
            if re.match(r"\s*(закона|Закона)\s+(об?\s+)?(ОСМС|обязательном социальном медицинском)", posle):
                a_m = "ОСМС"          # «п. 1 ст. 26 закона об ОСМС»: акт назван после номера
            elif re.match(r"\s*(Социального кодекса|Соцкодекса)", posle):
                a_m = "СК"
            elif re.match(r"\s*(закона|Закона|Кодекса Республики|Гражданского|Трудового|Бюджетного)", posle):
                continue             # статья другого акта (закон о праздниках и т. п.): не НК
        ps = [x.strip() for x in (m.group(3) or "").split(",")] if m.group(3) else [""]
        for p in ps:
            t = (a_m, m.group(2), p, (m.group(4) or "") if p == ps[-1] else "")
            if t not in res:
                res.append(t)
    return res


# ---------- версия 2, изменение 2: покрытие параметров, сочетаний и чтения ----------
SWITCH_RE = re.compile(r"^(reading|mode|abz|text|variant|gap_reading|\w+_reading|reading_\w+)$")


def _sig_params(func):
    import inspect
    try:
        sig = inspect.signature(func)
    except (TypeError, ValueError):
        return None
    return [p for p in sig.parameters.values()
            if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD) and p.name not in ("self", "cls")]


def f_args(expr: str, params):
    """{параметр: текст аргумента} для первого вызова f(...) в строке; не переданный: «=умолчание». Нет вызова f: None."""
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError:
        return None
    call = next((n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "f"), None)
    if call is None or any(isinstance(a, ast.Starred) for a in call.args):
        return None
    out = {}
    names = [p.name for p in params]
    for i, a in enumerate(call.args):
        if i < len(names):
            out[names[i]] = ast.unparse(a)
    for k in call.keywords:
        if k.arg:
            out[k.arg] = ast.unparse(k.value)
    for p in params:
        if p.name not in out:
            out[p.name] = "=" + repr(p.default)
    return out


def ne_usloviya(head):
    """{параметр: причина} из строк шапки «# параметр не условие: <имя>: <почему>»."""
    out = {}
    for v in head.get("параметр не условие", []):
        m = re.match(r"^\s*(\w+)\s*:\s*(\S.*)$", v)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def str_perechen(node, pname):
    """Строковые значения, с которыми код функции сравнивает параметр pname (==, !=, in, not in)."""
    vals = set()
    for n in ast.walk(node):
        if not isinstance(n, ast.Compare):
            continue
        sides = [n.left] + list(n.comparators)
        if not any(isinstance(x, ast.Name) and x.id == pname for x in sides):
            continue
        for x in sides:
            if isinstance(x, ast.Constant) and isinstance(x.value, str):
                vals.add(x.value)
            elif isinstance(x, (ast.Tuple, ast.List, ast.Set)):
                vals.update(e.value for e in x.elts if isinstance(e, ast.Constant) and isinstance(e.value, str))
    return vals


def _vyzovy(rows):
    """[(номер строки в rows, итог, вызов выполнено, вызов не выполнено)] строк с вызовами."""
    out = []
    for i, r in enumerate(rows):
        itog = (r.get("итог") or "").strip()
        if itog.startswith(("служебная", "без вызова")):
            continue
        out.append((i, itog, (r.get("вызов выполнено") or ""), (r.get("вызов не выполнено") or "")))
    return out


def check_pokrytie_parametrov(uid, node, head, rows, errs):
    """Каждый параметр различается между «вызов выполнено» и «вызов не выполнено» хотя бы в одной строке; у строкового
    параметра-перечня есть вызов со значением вне перечня; при двух и более параметрах-условиях есть строка, где меняются
    два сразу. Исключение: «# параметр не условие: <имя>: <почему>»."""
    try:
        params = _sig_params(resolve(uid))
    except Exception:
        return
    if not params:
        return
    excused = ne_usloviya(head)
    calls = _vyzovy(rows)
    if not calls:
        return
    pairs = []
    for i, itog, c1, c2 in calls:
        a1, a2 = f_args(c1, params), f_args(c2, params)
        if a1 is not None and a2 is not None:
            pairs.append((i, a1, a2))
    if not pairs:
        return
    uslovia = [p.name for p in params if p.name not in excused]
    for pn in uslovia:
        if not any(a1.get(pn) != a2.get(pn) for _, a1, a2 in pairs):
            errs.append(f"параметр {pn}: ни в одной строке «вызов выполнено» и «вызов не выполнено» не различаются по нему: "
                        f"условие нормы, которое он задаёт, не проверено. Добавь строку, где меняется {pn}, или строку шапки "
                        f"«# параметр не условие: {pn}: <почему>»")
    if len(uslovia) >= 2 and not any(sum(a1.get(pn) != a2.get(pn) for pn in uslovia) >= 2 for _, a1, a2 in pairs):
        errs.append(f"параметров-условий {len(uslovia)} ({', '.join(uslovia)}), но нет строки, где «вызов не выполнено» "
                    "отличается от «вызов выполнено» сразу двумя: сочетание условий не проверено (два условия нормы меняются в "
                    "одной строке: например, предел превышен и одновременно другой признак не выполнен)")
    for p in params:
        if p.name in excused:
            continue
        is_str = isinstance(p.default, str) or p.annotation is str or p.annotation == "str"
        if not is_str:
            continue
        vals = str_perechen(node, p.name)
        if not vals:
            continue
        if isinstance(p.default, str):
            vals.add(p.default)
        used = set()
        for _, a1, a2 in pairs:
            for a in (a1, a2):
                t = a.get(p.name, "")
                try:
                    v = ast.literal_eval(t) if not t.startswith("=") else ast.literal_eval(t[1:])
                except Exception:
                    continue
                if isinstance(v, str):
                    used.add(v)
        if not (used - vals):
            errs.append(f"строковый параметр {p.name}: код знает значения {', '.join(repr(x) for x in sorted(vals))}; нет вызова "
                        f"со значением вне этого перечня (что делает функция с видом, которого нет в списке: падает или молча "
                        f"проходит? Например вид из той же нормы, которого функция не знает)")


REF_RE = re.compile(r"стать(?:ей|и|ями|ям|ях|я|е)\s+((?:\d+(?:-\d+)?)(?:(?:\s*,\s*|\s+и\s+)\d+(?:-\d+)?)*)\s+настоящего Кодекса")


def otsylki(text: str):
    """Номера статей, названных отсылкой «статьей N настоящего Кодекса» (и «статей N и M ...»); диапазоны «273 –285» не берутся."""
    out = []
    for m in REF_RE.finditer(text or ""):
        for x in re.findall(r"\d+(?:-\d+)?", m.group(1)):
            if x not in out:
                out.append(x)
    return out


def prochitano_po_failam(values):
    """{путь: множество строк} по значениям «sources/...:a-b (что)» (шапка «прочитано» или столбец «источник»)."""
    out = {}
    for v in values:
        ref = (v or "").strip().split(" ", 1)[0].rstrip(":")
        try:
            path, a, b = parse_sources_ref(ref)
        except ValueError:
            continue
        out.setdefault(path, set()).update(range(a, b + 1))
        if re.search(r":\s*таблица, строки по поиску\s+\S", v or "") and (ROOT / path).exists():
            n = len((ROOT / path).read_text(encoding="utf-8").splitlines())
            if n > TABLICA_MIN:
                out[path].update(range(1, n + 1))     # статья из таблиц ставок: читаются строки по поиску, не все
    return out


TABLICA_MIN = 200       # «таблица, строки по поиску» разрешена для файлов статей длиннее 200 строк


def nepokrytye(path: str, have: set):
    """Непрочитанные непустые строки файла статьи (строка 1, заголовок, не обязательна), сжатые в диапазоны «3-7, 12»."""
    p = ROOT / path
    if not p.exists():
        return ""
    lines = p.read_text(encoding="utf-8").splitlines()
    n = posledniaya_stroka(lines)     # без заголовков следующего параграфа, главы, раздела и примечаний ИЗПИ в конце файла
    miss = [i for i in range(2, n + 1) if lines[i - 1].strip() and i not in have]
    if not miss:
        return ""
    rng, s = [], miss[0]
    for a, b in zip(miss, miss[1:] + [None]):
        if b != a + 1:
            rng.append(f"{s}" if s == a else f"{s}-{a}")
            s = b
    return ", ".join(rng)


def punkty_po_strokam(path: str, a: int, b: int):
    """Тексты пунктов файла статьи, в которые попадают строки a..b (статья без пунктов: весь текст)."""
    p = ROOT / path
    if not p.exists():
        return []
    lines = p.read_text(encoding="utf-8").splitlines()
    n = posledniaya_stroka(lines)
    marks = [i + 1 for i, l in enumerate(lines) if PUNKT_RE.match(l)]
    if not marks:
        return [" ".join(lines[1:n])]
    out = []
    for j, ln in enumerate(marks):
        end = marks[j + 1] - 1 if j + 1 < len(marks) else n
        if ln <= b and end >= a:
            out.append(" ".join(lines[ln - 1:end]))
    if a < marks[0]:                      # вводная часть статьи до п. 1
        out.append(" ".join(lines[max(a, 2) - 1:marks[0] - 1]))
    return out


def stati_dlya_chteniya(norms, citaty=None):
    """[(путь, почему)]: файл каждой статьи норм (читать целиком) и файлы статей-отсылок первого уровня.

    citaty=None (заготовка): отсылки из всех названных пунктов. citaty = ссылки «sources/...:a-b» строк единицы (столбец
    «sources» карточки, «источник» строк «цитата» и «условие» находки): отсылки только из пунктов названных статей, которые
    единица цитирует. Отсылки из статей-отсылок (второй уровень) не требуются."""
    out = []
    for act, st, p, _ in norms:
        if "-" in st:          # диапазон статей («ст. 275-282»): целиком не требуется, читать по смыслу
            continue
        f = article_file(act, st)
        if not f:
            continue
        name = fmt_norm((act, st, "", ""))
        if f not in [x[0] for x in out]:
            out.append((f, name))
        if citaty is not None:
            continue
        for pp in rasshirit_punkty(p) or [""]:
            for ref in otsylki(punkt_text(act, st, pp)):
                g = article_file(act, ref)
                if g and g not in [x[0] for x in out]:
                    out.append((g, f"отсылка из {fmt_norm((act, st, pp, ''))}"))
    if citaty is not None:
        named = {f: n for f, n in out}
        act_of_file = {}
        for act, st, _, _ in norms:
            f = article_file(act, st) if "-" not in st else None
            if f:
                act_of_file[f] = act
        for c in citaty:
            ref = (c or "").strip().split(" ", 1)[0]
            try:
                f, a, b = parse_sources_ref(ref)
            except ValueError:
                continue
            if f not in named:
                continue
            for txt in punkty_po_strokam(f, a, b):
                for r in otsylki(txt):
                    g = article_file(act_of_file[f], r)
                    if g and g not in [x[0] for x in out]:
                        out.append((g, f"отсылка из {named[f]}, строки {a}-{b} (цитируемый пункт)"))
    return out


def rasshirit_punkty(p: str):
    """«3-5» -> ['3', '4', '5']; «3» -> ['3']; пусто -> []."""
    if not p:
        return []
    m = re.fullmatch(r"(\d+)-(\d+)", p)
    if m and int(m.group(1)) < int(m.group(2)) <= int(m.group(1)) + 30:
        return [str(x) for x in range(int(m.group(1)), int(m.group(2)) + 1)]
    return [p]


def check_chtenie(norms, have, errs, kto="карточки", citaty=None):
    """Объединение диапазонов «прочитано» покрывает целиком файл каждой статьи норм и статей-отсылок из цитируемых пунктов."""
    for f, why in stati_dlya_chteniya(norms, citaty):
        miss = nepokrytye(f, have.get(f, set()))
        if miss:
            n = len((ROOT / f).read_text(encoding="utf-8").splitlines())
            errs.append(f"не прочитан целиком файл статьи {f} ({why}): нет строк {miss}. Прочитай статью целиком (условие "
                        f"в соседнем пункте меняет результат) и запиши «# прочитано: {f}:2-{n} (что нашёл)»")


PODPUNKT_RE = re.compile(r"^\s*(\d+(?:-\d+)?)\)\s")


def chasti_punkta(act: str, st: str, p: str):
    """Подпункты пункта («пп. 1)», ...), а если их нет, части пункта (непустые строки после первой): что должно стать строкой."""
    f, parts = punkt_lines(act, st, p)
    if not f or not p or not any(x[0] == "вводная часть пункта" for x in parts):
        return []
    lines = (ROOT / f).read_text(encoding="utf-8").splitlines()
    a = min(x[1] for x in parts if x[0] != "последняя часть статьи")
    b = max(x[2] for x in parts if x[0] != "последняя часть статьи")
    pp = [PODPUNKT_RE.match(l).group(1) for l in lines[a - 1:b] if PODPUNKT_RE.match(l)]
    if pp:
        return [f"пп. {x})" for x in pp]
    return [f"часть {k + 1}" for k, l in enumerate(l for l in lines[a - 1:b] if l.strip())]


def punkty_stati(act: str, st: str):
    f = article_file(act, st)
    if not f:
        return []
    lines = (ROOT / f).read_text(encoding="utf-8").splitlines()
    n = posledniaya_stroka(lines)
    return [PUNKT_RE.match(l).group(1) for l in lines[:n] if PUNKT_RE.match(l)]


def _punkty_iz(text: str, st_default: str):
    """{(статья, пункт): сколько подпунктов названо} из текста вида «НК ст. 258 п. 1, 5, 6; п. 13» или «п. 2 пп. 1)-6)»:
    «п. N» относится к последней названной перед ним статье (по умолчанию st_default)."""
    out = {}
    st = st_default
    for m in re.finditer(r"ст\.\s*(\d+)|(?<![п\w])п\.\s*(\d+(?:-\d+)?(?:\s*(?:,|и)\s*\d+(?:-\d+)?)*)((?:\s*пп\.\s*[\d\s,)и\-]+\))?)", text):
        if m.group(1):
            st = m.group(1)
            continue
        pps = m.group(3) or ""
        n_pp = 0
        for a_, b_ in re.findall(r"(\d+)\)\s*-\s*(\d+)\)", pps):
            n_pp += int(b_) - int(a_) + 1
        pps2 = re.sub(r"(\d+)\)\s*-\s*(\d+)\)", "", pps)
        n_pp += len(re.findall(r"\d+\)", pps2))
        for x in re.findall(r"\d+(?:-\d+)?", m.group(2)):
            for y in rasshirit_punkty(x):
                if st:
                    out[(st, y)] = out.get((st, y), 0) + max(1, n_pp)
    return out


def check_podpunkty(norms, head, rows, errs):
    """Версия 2.2, правило 2.3: каждому подпункту (части) названного пункта своя строка карточки или «# не условие»; пункты
    названной статьи вне названных: строка карточки, «# не условие» или «# пункт вне функции: ст. N п. M: почему»; обещание
    «строки карточки» в «# прочитано» без строк: ошибка."""
    po_punktu = {}
    for r in rows:
        for act, st, p, pp in norms_bare(r.get("норма") or ""):
            for x in rasshirit_punkty(p) or [""]:
                po_punktu[(st, x)] = po_punktu.get((st, x), 0) + 1
    stati = [st for act, st, p, pp in norms if "-" not in st]
    st0 = stati[0] if len(set(stati)) == 1 else ""
    ne_usl = {}
    for v in head.get("не условие", []):
        for k, c in _punkty_iz(v, st0).items():
            ne_usl[k] = ne_usl.get(k, 0) + c
    vne = set()
    for v in head.get("пункт вне функции", []):
        if ":" in v and v.split(":", 1)[1].strip():
            vne |= set(_punkty_iz(v.split(":", 1)[0], st0))
    nazvannye = set()
    for act, st, p, pp in norms:
        if "-" in st or act != "НК":
            continue
        for x in (rasshirit_punkty(p) or punkty_stati(act, st)):     # названа статья без пункта: все её пункты
            if (st, x) in nazvannye:
                continue
            nazvannye.add((st, x))
            if pp or (not p and (st, x) in vne):
                continue                     # назван один подпункт: строка нужна ему (проверка покрытия чтения и мутанты)
            chasti = chasti_punkta(act, st, x) or ["пункт"]
            est = po_punktu.get((st, x), 0) + ne_usl.get((st, x), 0)
            if est < len(chasti):
                errs.append(f"НК ст. {st} п. {x}: подпунктов (частей) {len(chasti)} ({', '.join(chasti[:12])}), строк карточки с этим "
                            f"пунктом в столбце «норма» и «# не условие» {est}: каждому подпункту своя строка (правило 2.3)")
    for st in dict.fromkeys(stati):
        if not any(a == "НК" and s_ == st for a, s_, _, _ in norms):
            continue
        for x in punkty_stati("НК", st):
            k = (st, x)
            if k not in nazvannye and po_punktu.get(k):
                # пункт вне названных, но строки по нему есть (он меняет результат): строка на каждый подпункт, как у названного
                chasti = chasti_punkta("НК", st, x) or ["пункт"]
                est = po_punktu.get(k, 0) + ne_usl.get(k, 0)
                if est < len(chasti):
                    errs.append(f"НК ст. {st} п. {x} (пункт вне докстринга, но со строками): подпунктов (частей) {len(chasti)} "
                                f"({', '.join(chasti[:12])}), строк и «# не условие» {est}: каждому подпункту своя строка (правило 2.3)")
                continue
            if k in nazvannye or ne_usl.get(k) or k in vne:
                continue
            errs.append(f"НК ст. {st} п. {x} (вне пунктов функции): нет строки карточки и нет «# пункт вне функции: ст. {st} п. {x}: "
                        "<почему не меняет результат функции>»")
    for v in head.get("прочитано", []):
        ref = (v or "").split(" ", 1)[0]
        m = re.search(r"/st_0*(\d+)\.txt", ref)
        if not m:
            continue
        for seg in re.split(r";", v):
            if re.search(r"строк\w* карточки|см\. строки", seg):
                for k in _punkty_iz(re.sub(r"^.*?\(", "", seg), m.group(1)):
                    if k[0] == m.group(1) and not po_punktu.get(k):
                        errs.append(f"«# прочитано» обещает строки карточки по НК ст. {k[0]} п. {k[1]}, а строк с этим пунктом нет")


def normy_kartochki(uid, node, rows=None):
    """Нормы единицы, статьи которых читаются целиком: докстринг и реестры покрытия (заново, не из шапки). Нормы строк
    карточки (столбец «норма») сюда не входят: статья-отсылка читается целиком как отсылка, её отсылки не требуются."""
    doc, reg = function_norms(uid, node, registry_index_cached())
    out = []
    for s in doc + [x.split(" (")[0] for x in reg]:
        for t in norms_in_text(s):
            if t not in out:
                out.append(t)
    return out


@functools.lru_cache(maxsize=1)
def registry_index_cached():
    return registry_index()


@functools.lru_cache(maxsize=1)
def core_functions_cached():
    return core_functions()


# ---------- версия 2, изменение 3: запрет пустой «служебной» ----------
NORM_WORD_RE = re.compile(r"sources/|НК ст\.|закон", re.IGNORECASE)


@functools.lru_cache(maxsize=1)
def _vyzyvayushchie():
    """{имя функции: [uid вызывающих функций ядра, у которых в докстринге есть норма]}."""
    out = {}
    for uid, (rel, node) in core_functions_cached().items():
        if not norms_in_text(ast.get_docstring(node) or ""):
            continue
        names = set()
        for n in ast.walk(node):
            if isinstance(n, ast.Call):
                if isinstance(n.func, ast.Name):
                    names.add(n.func.id)
                elif isinstance(n.func, ast.Attribute):
                    names.add(n.func.attr)
        for nm in names:
            out.setdefault(nm, []).append(uid)
    return out


def pereklyuchateli(params):
    return [p.name for p in params or [] if SWITCH_RE.match(p.name)]


def sluzhebnaya_nelzya(uid, node, mod_doc: str):
    """Причины, по которым итог «служебная» нельзя (пустой список: можно)."""
    why = []
    fdoc = ast.get_docstring(node) or ""
    for txt, where in ((fdoc, "докстринг функции"), (mod_doc or "", "докстринг модуля")):
        m = NORM_WORD_RE.search(txt)
        if m:
            why.append(f"{where} называет норму («{m.group(0)}»)")
    try:
        sw = pereklyuchateli(_sig_params(resolve(uid)))
    except Exception:
        sw = []
    if sw:
        why.append(f"есть параметр-переключатель {', '.join(sw)}")
    name = uid.split("::", 1)[1].split(".")[-1]
    callers = [c for c in _vyzyvayushchie().get(name, []) if c != uid]
    if callers:
        why.append(f"её вызывает функция с нормой: {', '.join(callers[:3])}")
    return why


def check_sluzhebnaya(uid, node, mod_doc, rows, errs, ne_usl):
    """«Служебная» нельзя, если функция или модуль называют норму, есть переключатель или вызывающий с нормой. Тогда не
    меньше трёх строк с вызовами (если в докстринге и реестрах норм нет). Переключатель: строка «развилка», где вызовы
    различаются переключателем и дают разные результаты."""
    why = sluzhebnaya_nelzya(uid, node, mod_doc)
    sl = [i for i, r in enumerate(rows) if (r.get("итог") or "").strip().startswith("служебная")]
    if sl and why:
        errs.append(f"итог «служебная» нельзя: {'; '.join(why)}. Карточка обычная: условия нормы строками «совпало», "
                    "«расхождение», «не закодировано»; для переключателя строка «развилка»; не меньше трёх строк с вызовами")
    if why:
        doc, reg = function_norms(uid, node, registry_index_cached())
        n_calls = len(_vyzovy(rows))
        if not doc and not reg and n_calls < 3:
            errs.append(f"у функции нет норм в докстринге и реестрах, но «служебная» нельзя ({why[0]}): нужно не меньше трёх "
                        f"строк с вызовами, есть {n_calls}")
    try:
        params = _sig_params(resolve(uid))
    except Exception:
        params = []
    for sw in pereklyuchateli(params):
        if sw in ne_usl:
            continue
        ok = False
        for i, itog, c1, c2 in _vyzovy(rows):
            if itog != "развилка":
                continue
            a1, a2 = f_args(c1, params), f_args(c2, params)
            if not a1 or not a2 or a1.get(sw) == a2.get(sw):
                continue
            try:
                r1, r2 = run_call(c1, uid), run_call(c2, uid)
            except Exception:
                continue
            if not same(r1, r2):
                ok = True
        if not ok:
            errs.append(f"переключатель {sw}: нет строки «развилка», где «вызов выполнено» и «вызов не выполнено» различаются "
                        f"по {sw} (вариант А и вариант Б) и дают разные результаты: найди пример, на котором варианты "
                        f"расходятся, или «# параметр не условие: {sw}: <почему варианты всегда совпадают>»")
