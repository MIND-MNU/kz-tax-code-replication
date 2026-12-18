"""Реестры связей и институтов первой волны.

docs/svyazi.csv: каждое упоминание другой нормы в статьях первой волны (из docs/scope.md): откуда (статья,
пункт, подпункт), текст упоминания, куда (акт, статья, пункт, подпункт, если удалось разобрать), в волне ли цель.
docs/instituty.csv: понятия, определённые в главе 1 и в определительных статьях первой волны, и число статей
первой волны, где встречается первое слово понятия (грубая оценка; точные места уточняет исполнитель).
Отсылки вида «законодательством Республики Казахстан о <предмет>» (бухучёт, оценочная деятельность, трансфертное ценообразование, недра и др., около 100 мест)
к актам вне sources в реестр не заносятся: нормы акта в модель не входят, число или признак передаёт вызывающий (В-14 п. 7); в реестре только отсылки к актам из sources
(ОСМС, Соцкодекс, закон о республиканском бюджете, о социальной защите) и к актам, чьё значение входит в расчёт.
В-31 п. 2: отсылки к актам Правительства, органов и Национального Банка, которые задают только порядок, форму, документ-условие или срок процедуры (на сумму налога не влияют при выполненном условии), в реестр не заносятся, как и отсылки к законодательству о предмете (В-14 п. 7); заносятся акты, задающие сумму, ставку, норму, перечень или критерий (В-31 п. 1). В-33 п. 2: то же для документов, соглашений и международных договоров в роли условия, формы или порядка (копии договоров, соглашения о переработке, форма заявления): строк нет, заносятся только договоры, от которых зависит освобождение (ст. 479 п. 1 пп. 4)).
Повторный запуск сохраняет проставленные статусы (ключ: откуда + текст упоминания; для институтов: понятие).
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCOPE_ROW = re.compile(r"^\| (\d+(?:-\d+)?) \| .* \| (sources/\S+) \|$")
PUNKT = re.compile(r"^(\d+(?:-\d+)?)\.\s+\S")
PODP = re.compile(r"^(\d+(?:-\d+)?)\)\s*\S")
WAVE = 2 if "--wave" in sys.argv and sys.argv[sys.argv.index("--wave") + 1] == "2" else 1
DOCS = ROOT / "docs" / ("v2" if WAVE == 2 else "")
NUM = r"\d+(?:-\d+)?"
LIST = rf"{NUM}\)?(?:(?:\s*,\s*|\s+и\s+|\s+или\s+|\s*[-–]\s*){NUM}\)?)*"
REF = re.compile(
    rf"(?:(?:подпункт\w*|пп\.)\s+(?P<pp>{LIST})\s+)?"
    rf"(?:(?:пункт\w*|п\.)\s+(?P<p>{LIST})\s+)?"
    rf"(?:(?:стат(?:ь\w*|ей)|ст\.)\s+(?P<st>{LIST})|(?P<pg>параграф\w*)\s+(?P<pgn>{NUM})\s+(?:(?P<pgk>главы|раздела)\s+(?P<pgkn>{NUM})|настоящей\s+(?P<pgs>главы))|(?P<gl>глав\w*)\s+(?P<gln>{LIST})|(?P<rz>раздел\w*)\s+(?P<rzn>{LIST}))"
    rf"(?=(?P<tail>[^.;]{{0,120}}))", re.I)
INTERNAL = re.compile(rf"(?:подпункт\w*\s+(?P<pp>{LIST})\s+)?(?:пункт\w*)\s+(?P<p>{LIST})\s+настоящей статьи", re.I)
INTERNAL2 = re.compile(
    rf"(?:(?P<w>подпункт\w*|абзац\w*|част\w*)\s+(?P<pp>(?:(?<=подпункта )|(?<=подпунктов )|(?<=подпунктами )|(?<=подпунктах )|(?<=подпункте )|(?<=подпунктом )|(?<=подпункту ))(?:{LIST})|[^\s,.;]+(?:\s+(?:и|или)\s+[^\s,.;]+)?)\s+)?настоящ(?:его|ей)\s+(?P<kind>пункта|подпункта|параграфа|главы)", re.I)   # В-34 п. 2: перечень подпунктов целиком
INTERNAL3 = re.compile(rf"(?:подпункт\w*\s+(?P<pp>{LIST})\s+)?част\w*\s+(?:первой|второй|третьей|четвертой|четвёртой|пятой)\s+настоящей\s+статьи", re.I)   # В-14 п. 10: «части первой настоящей статьи»
# В-35 п. 4: «голая» внутренняя отсылка «пункта N» / «подпунктов ... пункта N» без статьи считается отсылкой в ту же статью
BARE = re.compile(rf"(?:подпункт\w*\s+(?P<pp>{LIST})\s+)?\bпункт\w*\s+(?P<p>{LIST})(?!\d|\)|\s*(?:,|и|или|[-–])\s*\d|\s+(?:статьи|статье|статью|статей|ст\.|настоя))", re.I)
ACT = re.compile(r"(настоящего Кодекса|Социального кодекса|Кодекса Республики Казахстан[^,;]{0,80}|"
                 r"Закона Республики Казахстан[^,;]{0,120}|законодательств\w+ Республики Казахстан[^,;]{0,80})")
ACT_NK = re.compile(r"Налогов\w+\s+кодекс\w*|Кодекс\w*\s+Республики\s+Казахстан\s+[«\"]*О\s+налогах", re.I)    # В-8 п. 6: Налоговый кодекс в текстах Соцкодекса и закона об ОСМС
NAMED = re.compile(r"(?:Закон\w*|Конституционн\w+\s+закон\w*|(?:[А-ЯA-Z]\w+\s+)?[Кк]одекс\w*)\s+Республики\s+Казахстан\s+[«\"“]([^»\"”]{3,140})[»\"”]")   # В-8в: акт по названию без статьи
OTHER_CODE = re.compile(r"((?:Гражданск|Уголовн|Административн|Предпринимательск|Трудов|Земельн|Экологическ|Бюджетн)\w+(?:\s+процессуальн\w+|\s+процедурно-процессуальн\w+)?\s+[Кк]одекс\w*)")   # Ж2-21 п. 7: акт после номера статьи
SOC = re.compile(r"Социальн\w+\s+кодекс\w*(?:\s+Республики\s+Казахстан)?", re.I)   # В-11 п. 4а: Соцкодекс по названию без статьи
PLURAL = re.compile(r"(?:закон\w*)\s+Республики\s+Казахстан\s+((?:[«\"“][^»\"”]{3,140}[»\"”](?:\s*,\s*|\s+и\s+)?){2,})", re.I)   # В-11 п. 4б: «законами Республики Казахстан «А», «Б»»
QUOTED = re.compile(r"[«\"“]([^»\"”]{3,140})[»\"”]")
ENTREPR = re.compile(r"Предпринимательск\w+\s+кодекс\w*(?:\s+Республики\s+Казахстан)?", re.I)   # В-11 п. 4в
SOC_PROT = re.compile(r"законодательств\w+\s+Республики\s+Казахстан\s+о\s+социальной\s+защите", re.I)   # В-11 п. 4г
TERM = re.compile(r"^\d+(?:-\d+)?\)\s*([^–—:]{2,90}?)\s+[–—-]\s+\S")
# В-34 п. 3: пункты, где одинаковые упоминания акта несут разный смысл (вторая строка получает «[вхождение 2]»)
NUMBERED = {("Глава 77", "721", "3", ""), ("Глава 77", "721", "4", ""), ("Глава 94", "822", "1", "")}
LINK_FIELDS = ["глава", "статья", "пункт", "подпункт", "упоминание", "акт", "цель статья", "цель пункт",
               "цель подпункт", "цель в волне", "статус", "где", "примечание"]
INST_FIELDS = ["понятие", "определено", "статей волны с первым словом", "статус", "где", "примечание"]


NEXT_REF = re.compile(r"\b(?:стат(?:ь\w*|ей)|ст\.|пункт\w*|подпункт\w*|глав\w+)\s+\d", re.I)


def own_tail(tail):
    """В-11 п. 6: акт берётся из слов сразу после номера, до начала следующей ссылки в той же строке (иначе «Налоговый кодекс» второй ссылки приписывается первой)."""
    tail = tail or ""
    m = NEXT_REF.search(tail)
    if m and not re.fullmatch(r"[\s,]*(?:и|или)?[\s,]*", tail[:m.start()]):   # «статьями 86 и 87 и статьями 185 ... настоящего Кодекса»: общий акт в конце перечня
        return tail[:m.start()]
    return tail


def scope():
    chap, out = "", []
    for l in (DOCS / "scope.md").read_text(encoding="utf-8").splitlines():
        if l.startswith("## Глава"):
            chap = l[3:].split(".")[0]
        m = SCOPE_ROW.match(l)
        if m:
            out.append((chap, m.group(1), ROOT / m.group(2)))
    return out


SUNSET_NOTE = re.compile(r"^(?P<what>(?:Абзац \w+ подпункта|Подпункт|Часть \d+ пункта|Пункт|Статья|Глава)\s*(?P<n1>\d+(?:-\d+)?\)?)?(?:\s+пункта\s+(?P<n2>\d+))?)"
                         r"\s+действует до (?P<date>\d{2}\.\d{2}\.\d{4}) в соответствии с п\.п\. (?P<k>\d+)\) п\.(?P<pn>\d+) ст\.(?P<art>\d+)")


def sunset_note(line, p, pp):
    """В-10в: примечание ИЗПИ о сроке действия («Подпункт 18) действует до 01.01.2029 в соответствии с п.п. 3) п.2 ст.848»). Относится к СЛЕДУЮЩЕМУ элементу:
    возвращает (p, pp, текст с отсылкой, понятной REF) для нового элемента или None."""
    m = SUNSET_NOTE.match(line)
    if not m:
        return None
    what, n1, n2 = m.group("what"), m.group("n1"), m.group("n2")
    if what.startswith("Подпункт") or what.startswith("Абзац"):
        tp, tpp = p, n1
    elif what.startswith("Часть"):
        tp, tpp = n1, ""
    elif what.startswith("Пункт"):
        tp, tpp = n1, ""
    else:
        tp, tpp = "", ""
    text = f"срок до {m.group('date')}: подпунктом {m.group('k')}) пункта {m.group('pn')} статьи {m.group('art')} настоящего Кодекса (примечание ИЗПИ к: {re.sub(r'(Абзац|Статья|Глава|Часть|Пункт|Подпункт)', lambda x: x.group(1)[:3] + '.', what)})"
    return tp, tpp, text


RANGE = re.compile(r"(\d+)(?:\s*–\s*|\s+-\s+)(\d+)")
SINGLE = re.compile(r"\d+(?:-\d+)?")


def targets_in_wave(tgt, wave_set):
    """В-7в: «цель в волне» для перечней и диапазонов статей («86 и 87», «258 – 273», «101-1 и 102-1»): да (все в волне), нет (ни одной), частично.
    Цели вида «глава N», «раздел N» не проверяются (пусто). Диапазон: числа через « – » или « - »; «101-1» (дефис без пробелов) один номер статьи."""
    if tgt.startswith(("глава", "раздел")):
        return ""
    nums = []
    rest = tgt
    for m in RANGE.finditer(tgt):
        nums += [str(i) for i in range(int(m.group(1)), int(m.group(2)) + 1)]
    rest = RANGE.sub(" ", tgt)
    nums += SINGLE.findall(rest)
    if not nums:
        return ""
    hit = [n in wave_set for n in nums]
    return "да" if all(hit) else ("нет" if not any(hit) else "частично")


def term_of(line):
    """Г-14: понятие из строки определения «N) термин – определение». Составное понятие («юридическое лицо – нерезидент – организация, ...»): если после
    первого тире идёт короткий оборот и второе тире, и оборот не повторяет начало термина, термин включает его; «юридическое лицо – юридическое лицо – резидент, ...»
    (ст. 3 пп. 9) остаётся «юридическое лицо». Возвращает строку или None."""
    m = TERM.match(line)
    if not m:
        return None
    term = m.group(1).strip().strip("«»\"")
    rest = line[m.end() - 1:]
    m2 = re.match(r"^([^–—:,]{2,60}?)\s+[–—]\s+\S", rest)
    if m2 and "(" not in term and not m2.group(1).lower().startswith(term.lower()):
        term = f"{term} – {m2.group(1).strip()}"
    return term


def units(path):
    p = pp = prev = ""
    for l in path.read_text(encoding="utf-8").splitlines()[1:]:
        l = l.strip()
        if not l or l.startswith(("Сноска.", "Примечание ИЗПИ", "Вниманию пользователей")):
            continue
        sn = sunset_note(l, p, pp)
        if sn:
            yield sn
            continue
        m = PUNKT.match(l)
        if m:
            p, pp = m.group(1), ""
        else:
            m = PODP.match(l)
            if m:
                pp = m.group(1) + ")"
            elif pp and l[0].isupper() and prev.endswith(".") and not prev.startswith(("Сноска", "Примечание")) and PODP.match(prev) and l.startswith("Для целей") and l.endswith(":"):
                pp = ""           # В-51 п. 2: часть, начатая с заглавной после подпунктов без номера, к последнему подпункту не относится
        yield p, pp, l
        prev = l


def load(path, key):
    if not path.exists():
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {key(d): d for d in csv.DictReader(f)}


def save(path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    sc = scope()
    sys.path.insert(0, str(ROOT / "tools"))
    from make_coverage import EXTRA          # дополнительные акты: Соц. кодекс, ОСМС (только волна 1)
    sc_extra = [(ch, art.replace("_", "-"), ROOT / f) for ch, f, art in EXTRA] if WAVE == 1 else []
    wave = {a for _, a, _ in sc}
    wave.add("848")   # В-34 п. 4: ст. 848 (переходные положения) закодирована построчно, docs/pokrytie.csv Раздел 22, статус «код»
    wave_extra = {}
    for ch, art, _ in sc_extra:
        wave_extra.setdefault(ch, set()).add(art)
    out = DOCS / "svyazi.csv"
    have = load(out, lambda d: (d["глава"], d["статья"], d["пункт"], d["подпункт"], d["упоминание"]))
    rows, seen = [], set()
    for chap, art, path in sc + sc_extra:
        for p, pp, line in units(path):
            if re.match(r"^Статья \d+(?:-\d+)? действует до", line):     # В-12 п. 8: примечание о сроке действия, не отсылка
                continue
            found = []
            for m in REF.finditer(line):
                act_m = ACT.search(own_tail(m.group("tail")))
                oc_m = None if act_m else OTHER_CODE.match(own_tail(m.group("tail")).lstrip())
                act = oc_m.group(1) if oc_m else act_m.group(1) if act_m else ("настоящий Закон (ОСМС)" if chap == "ОСМС" else "не указан (вероятно, настоящий Кодекс)")   # В-12 п. 5
                nk_ref = chap in ("Соц. кодекс", "ОСМС") and bool(ACT_NK.search(own_tail(m.group("tail"))))
                if nk_ref:
                    act = "Налоговый кодекс"
                qm = re.match(r'Закон\w*\s+Республики\s+Казахстан\s+["«“]([^"»”]{3,140})["»”]', act)
                if qm and not nk_ref:      # В-34 п. 3: в столбце «акт» только название закона, без захваченного хвоста
                    act = qm.group(1)
                if m.group("st"):
                    tgt = m.group("st")
                elif m.group("pg"):                      # В-14 п. 4: «параграфом 4 главы 25», «параграфе 4 настоящей главы»
                    chn = m.group("pgkn") if m.group("pgk") else re.sub(r"\D", "", chap)
                    tgt = f"{m.group('pgk') and m.group('pgk')[:-1] + 'а' or 'глава'} {chn} параграф {m.group('pgn')}".replace("главы", "глава").replace("раздела", "раздел")
                elif m.group("gl"):
                    tgt = "глава " + m.group("gln")
                else:
                    tgt = "раздел " + m.group("rzn")
                text = m.group(0).strip()
                if act_m or oc_m:
                    text += " " + (act_m or oc_m).group(1)
                if qm and not nk_ref:      # В-51 п. 3: хвост после закрывающей кавычки названия закона в упоминание не входит
                    text = re.sub(r'(["»”])\s+\S.*$', r'\1', text, count=1)
                found.append((text, act, tgt, m.group("p") or "", m.group("pp") or ""))
            ref_spans = [(r.start(), r.start() + len(r.group(0)) + len(own_tail(r.group("tail")))) for r in REF.finditer(line)]
            for m in NAMED.finditer(line):               # В-8в: ссылка на акт по названию, если статьи рядом нет
                name = m.group(1).strip()
                if (chap, art, p, pp) in NUMBERED and any(a <= m.start() < b for a, b in ref_spans):
                    continue                              # В-53 п. 2: название закона внутри ссылки «статьи 26 Закона ...» уже в строке этой ссылки, второй строки не нужно
                if name.startswith("О налогах и других обязательных платежах") or (any(name[:30] in t for t, *_ in found) and (chap, art, p, pp) not in NUMBERED):
                    continue
                found.append((m.group(0), name, "", "", ""))
            for m in SOC.finditer(line):                 # В-11 п. 4а: «Социальным кодексом Республики Казахстан» без статьи (в Соцкодексе и ОСМС тоже встречается: берём только НК)
                if chap in ("Соц. кодекс", "ОСМС"):
                    continue
                found.append((m.group(0), "Социальный кодекс", "", "", ""))
            for m in PLURAL.finditer(line):
                for q in QUOTED.finditer(m.group(1)):
                    name = q.group(1).strip()
                    if any(a == name for _, a, *_ in found):
                        continue
                    found.append(("закон Республики Казахстан «" + name + "» (перечень)", name, "", "", ""))
            for m in ENTREPR.finditer(line):
                found.append((m.group(0), "Предпринимательский кодекс", "", "", ""))
            for m in SOC_PROT.finditer(line):
                found.append((m.group(0), "законодательство о социальной защите", "", "", ""))
            for m in INTERNAL.finditer(line):
                found.append((m.group(0), "настоящая статья", art, m.group("p"), m.group("pp") or ""))
            for m in ([] if line.startswith("срок до") else BARE.finditer(line)):            # В-35 п. 4 (примечание о сроке само ссылается на ст. 848)
                if re.match(r"[^.;]*?(?<![\w])статьи\s+\d", line[m.end():]) and not re.match(r"[^.;]*?настоящ[^.;]*?(?<![\w])статьи\s+\d", line[m.end():]):
                    continue                          # дальше в предложении «статьи N» другого акта: «пункта 2 и подпунктов ... пункта 2-1 статьи 36 Кодекса ...»
                found.append((m.group(0), "настоящая статья", art, m.group("p"), m.group("pp") or ""))
            for m in INTERNAL3.finditer(line):       # В-14 п. 10
                found.append((m.group(0), "настоящая статья", art, "", m.group("pp") or ""))
            for m in INTERNAL2.finditer(line):       # А-46: ссылки внутри пункта, подпункта, параграфа, главы
                if m.group("kind") == "главы" and re.search(r"параграф\w*\s+\d+\s*$", line[:m.start()]):
                    continue                          # В-16 п. 2: «параграфом 3 настоящей главы» уже разобран REF
                found.append((m.group(0), "настоящая статья", art, p if m.group("kind") in ("пункта", "подпункта") else "", (m.group("pp") if (m.group("w") or "").lower().startswith("подпункт") else "") if m.group("kind") == "пункта" else (pp if m.group("kind") == "подпункта" else "")))
            for text, act, tgt, tp, tpp in found:
                k = (chap, art, p, pp, text)
                if k in seen:
                    # В-34 п. 3: повторное упоминание того же текста в пункте с другим смыслом (другая часть, другой оборот)
                    # получает номер вхождения и свою строку; первое вхождение сохраняет прежний ключ и статус.
                    if not (act in ("Социальный кодекс",) or act.startswith(("Об ", "Закона"))) or (chap, art, p, pp) not in NUMBERED:
                        continue
                    n = 2
                    while (chap, art, p, pp, f"{text} [вхождение {n}]") in seen:
                        n += 1
                    text = f"{text} [вхождение {n}]"
                    k = (chap, art, p, pp, text)
                seen.add(k)
                in_wave = ""
                if act == "Налоговый кодекс":
                    in_wave = targets_in_wave(tgt, wave)
                elif act.startswith(("настоящ", "не указан")):
                    in_wave = targets_in_wave(tgt, wave_extra.get(chap, wave))
                d = have.pop(k, {}) or {}
                if not tgt and not tp and not tpp and d.get("цель статья"):       # В-51 п. 1: ручные цели (В-49 п. 2) не стирать
                    tgt, tp, tpp, in_wave = d["цель статья"], d["цель пункт"], d["цель подпункт"], d["цель в волне"]
                rows.append({"глава": chap, "статья": art, "пункт": p, "подпункт": pp, "упоминание": text,
                             "акт": act, "цель статья": tgt, "цель пункт": tp, "цель подпункт": tpp,
                             "цель в волне": in_wave, "статус": d.get("статус", ""), "где": d.get("где", ""),
                             "примечание": d.get("примечание", "")})
    rows += list(have.values())
    save(out, LINK_FIELDS, rows)
    print(f"{out.relative_to(ROOT)}: связей {len(rows)}, без статуса {sum(1 for r in rows if not r['статус'])}",
          file=sys.stderr)

    texts = {a: path.read_text(encoding="utf-8").lower() for _, a, path in sc}
    defs = [a for a in texts]  # термины ищем во всех статьях волны, где есть «понятия» или строки «N) термин – »
    iout = DOCS / "instituty.csv"
    ihave = load(iout, lambda d: d["понятие"])
    irows, iseen = [], set()
    defin = set()
    for l in (DOCS / "scope.md").read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in l.strip("|").split("|")]
        if SCOPE_ROW.match(l) and len(c) >= 4 and (c[2] == "определение" or "онят" in c[1]):
            defin.add(c[0])
    for chap, art, path in sc:
        if art not in defin:
            continue
        for p, pp, line in units(path):
            term = term_of(line)
            if not term or not pp:
                continue
            if len(term.split()) > 9 or term.lower() in iseen:
                continue
            iseen.add(term.lower())
            first = re.sub(r"[^\w-]", "", term.split()[0].lower())[:-2] or term.split()[0].lower()
            n = sum(1 for a, t in texts.items() if a != art and first in t)
            d = ihave.pop(term, {}) or {}
            irows.append({"понятие": term, "определено": f"НК ст. {art} п. {p} пп. {pp}",
                          "статей волны с первым словом": n, "статус": d.get("статус", ""),
                          "где": d.get("где", ""), "примечание": d.get("примечание", "")})
    irows += list(ihave.values())
    save(iout, INST_FIELDS, irows)
    print(f"{iout.relative_to(ROOT)}: понятий {len(irows)}", file=sys.stderr)


if __name__ == "__main__":
    main()
