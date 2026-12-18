"""В3-31 (11.42): переносы между формами в приказе: «переносится / переносятся в строку X». Для каждого места: строка файла, целевая строка X,
описана ли целевая строка в приказе фразой «в строке X указывается / предназначена». Девять мест с переносом не в ту строку разобраны вручную (Н3.7-31)."""
import re
from pathlib import Path

FORMS = Path(__file__).resolve().parents[2] / "sources" / "forms" / "formy_nalogovoy_otchetnosti_rus.txt"
PER = re.compile(r"(?:переносится|переносятся)\s+в\s+строк[уиа]\s+([\d.]+(?:\s+[IVX]+)?(?:\s+[А-ЯA-Z]\b)?)")
# строка файла: (что написано, что должно быть по пояснению целевой строки)
KNOWN_WRONG = {
    3650: ("220.01.058 I", "220.01.059 I"),
    3597: ("220.01.003", "220.01.018"),
    4590: ("270.01.011", "270.02.010"),
    5329: ("400.00.010", "400.00.015"),
    5352: ("400.00.013", "400.00.018"),
    5110: ("400.02.013", "400.02.014"),
    5111: ("400.03.016", "400.03.014"),
    5320: ("400.00.005, 006, 007 из 400.05.007C, 008C, 009C", "400.05.003 С, 006 С, 009 С"),
    5368: ("400.00.007", "400.00.008"),
    # В3-38 п. 7-8 (исполнитель 7): 270.09 -> 270.00 (строк нет, зачёт в 270.01.002 II, V, 270.01.003 I) и 150.10 (прибыль КИК как вычет, зачёт в убыток)
    4587: ("270.00.001 I А", "270.01.002 II (по предмету доход графы F; зачёт графы G это 270.01.011)"),
    4588: ("270.00.001 II", "270.01.002 V п. 2)"),
    4589: ("270.00.002 I", "270.01.003 I"),
    2484: ("150.01.046", "150.01.054 (прибыль КИК это доход, не вычет)"),
    2485: ("150.02.039", "150.02.048 с кодом 2"),
    2487: ("150.01.056 II", "150.01.066 I (зачёт ст. 346)"),
    2488: ("150.02.049 II", "150.02.060 I (зачёт ст. 346)"),
    2490: ("150.01.056 VII", "строки нет (графа R)"),
    2491: ("150.02.049 VII", "строки нет (графа R)"),
}


def lines():
    return FORMS.read_text(encoding="utf-8").split("\n")


def transfers():
    L = lines()
    text = "\n".join(L)
    out = []
    for i, line in enumerate(L, 1):
        for m in PER.finditer(line):
            tgt = re.sub(r"\s+", " ", m.group(1)).strip().rstrip(".")
            base = tgt.split(" ")[0]
            defined = bool(re.search(r"в строке %s\b" % re.escape(tgt), text)) or bool(re.search(r"строка %s\b" % re.escape(tgt), text))
            out.append((i, tgt, base, defined))
    return out


# В3-32 п. 2: проверка «цель переноса и встречная фраза целевой строки совпадают»
CODE = re.compile(r"\d{3}\.\d{2}\.(?:\d{3}|[A-Z]\d{6})\s*[IVX]*\s*[А-ЯA-Z]?(?!\w|\.\d)")
# В3-39 п. 1: встречная фраза в любом регистре и форме: «В данную строку переносится(ятся) ...», «в строку X переносится сумма, отраженная
# в строке Y», «путем переноса значения строки Y»; сравниваются коды строк, формы и графы.
COUNTER = re.compile(r"(?i)в\s+данную\s+строку\s+перенос(?:ит|ят)\w*(?P<a>[^;]*)|путем\s+переноса\s+значени\w+\s+строк\w+(?P<b>[^;]*)")
COUNTER2 = re.compile(r"(?i)в\s+строку\s+(?P<t>\d{3}\.\d{2}\.\d{3}(?:\s+[IVXА-ЯA-Z]{1,3})?)\s+перенос(?:ит|ят)\w*\s+сумм\w+,?\s+отраженн\w+\s+в\s+строк\w+\s+(?P<y>[^;]*)")
# В3-54 п. 1: встречная фраза в описании целевой строки: «в строке X переносится сумма (определяемая суммой строк Y / отраженная в строке Y)»,
# «Переносится значение графы / строки Y», «Данная сумма переносится из строки Y», «переносится из строки Y»
COUNTER3 = re.compile(r"(?i)перенос(?:ится|ятся)\s+(?:из\s+строки\s+|значени\w+\s+|сумма,?\s+(?:определяем\w+\s+суммой\s+строк\s+|отраженн\w+\s+в\s+строке\s+)?)(?P<y>[^;]*)")
GRAPH = re.compile(r"(?i)граф\w*\s+([A-ZА-Я]{1,2})\b")
_LAT = str.maketrans("АВЕКМНОРСТХ", "ABEKMHOPCTX")
FORM = re.compile(r"(?<![\d.])\d{3}\.\d{2}(?![\d.])")


def norm(c):
    return re.sub(r"\s+", "", c).upper().replace("C", "С").replace("B", "В")


def counter_phrase(tgt):
    """Встречная фраза целевой строки: (коды Y, формы Y, графы Y) или None."""
    L = lines()
    for l in L:
        if re.search(r"в строке %s\b" % re.escape(tgt), l):
            m = COUNTER.search(l)
            if m:
                fr = m.group("a") or m.group("b") or ""
                return [norm(c) for c in CODE.findall(fr)], FORM.findall(fr), [g.upper().translate(_LAT) for g in GRAPH.findall(fr)]
    for l in L:
        if re.search(r"(?i)в\s+строк[еу]\s+%s(?!\w)" % re.escape(tgt), l):
            m = COUNTER3.search(l)
            if m:
                fr = m.group("y")
                return [norm(c) for c in CODE.findall(fr)], FORM.findall(fr), [g.upper().translate(_LAT) for g in GRAPH.findall(fr)]
    for l in L:
        for m in COUNTER2.finditer(l):
            if norm(m.group("t")) == norm(tgt):
                fr = m.group("y")
                return [norm(c) for c in CODE.findall(fr)], FORM.findall(fr), []
    return None


def check_counter():
    """Для каждого переноса: (строка, цель, Y, коды-источники, вердикт, графа-источник, графы Y).
    вердикт: «совпадает», «расходится» (коды строк не пересекаются), «расходится по графе» (графы названы и разные),
    «нет встречной фразы», «источник не назван» (нет ни кода, ни графы-формы для сравнения)."""
    L = lines()
    out = []
    for i, tgt, base, defined in transfers():
        cp = counter_phrase(tgt)
        head = re.split(r"(?i)перенос", L[i - 1])[0]
        src = [norm(c) for c in CODE.findall(head)]
        sg = [g.upper().translate(_LAT) for g in GRAPH.findall(head)]
        if cp is None:
            v, y, yg = "нет встречной фразы", None, []
        else:
            y, yf, yg = cp
            if src and y:
                ok = any(a.startswith(b) or b.startswith(a) for a in y for b in src)  # 300.02.014 и 300.02.014В: одна строка
                v = "совпадает" if ok else "расходится"
            elif sg and yg:
                v = "совпадает" if set(sg) & set(yg) else "расходится по графе"
            else:
                v = "источник не назван"
        out.append((i, tgt, y, src, v, sg, yg))
    return out
