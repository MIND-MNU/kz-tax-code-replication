"""Выписки цели по тексту в смысловых сертификатах lean/Certificates/smysl_*.lean (Б3-48 п. 2).
Строки берутся из sources/nk/st_NNNN.txt: абзац пункта (или подпункта) и его подпункты."""
import re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = {
 # файл: (ст. по тексту, пункт, подпункт, ст. по смыслу, пункт, подпункт)
 "smysl_N_29_480": (493, "6", None, 493, "5", None),
 "smysl_N_38_346": (228, "T", None, 335, "1", None),
 "smysl_N2_14_a_615": (322, "T", None, 331, "T", None),
 "smysl_N2_4_25_808": (761, "2", "2", 807, "2", "2"),
 "smysl_N2_4_45_533": (532, "3", "1", 532, "4", "1"),
 "smysl_N2_2_20_531": (521, "1", "1", 521, "1", None),
 "smysl_N2_2_14_640": (640, "3", None, 640, "8", None),
 "smysl_N2_1_3_127": (127, "1", None, 127, "2", None),
 "smysl_N2_5_1_541": (536, "T", None, 537, "4", None),
 "smysl_N2_3_10_700": (686, "T", None, 699, "3", None),
 "smysl_N2_4_12_592": ("O", "979", None, "O", "984", None),
 "smysl_N_41_443": ("O", "788", None, "O", "479", None),
 "smysl_N2_3_4_683": (683, "7", "5", 687, "1", None),
}
def parse(st):
    lines = (ROOT/f"sources/nk/st_{st:04d}.txt").read_text(encoding="utf-8").splitlines()
    return lines
def para(st, pt, sub):
    if st == "O":
        return [(ROOT/"sources/nk/_оглавление.md").read_text(encoding="utf-8").splitlines()[int(pt)-1].lstrip("# ")]
    lines = parse(st)
    if pt == "T":
        return [lines[0]]
    out, on = [], False
    for ln in lines[1:]:
        m = re.match(r"^(\d+(?:-\d+)?)\. ", ln)
        if m:
            if on: break
            on = (m.group(1) == pt)
        if on: out.append(ln)
    if not out: sys.exit(f"нет пункта {st} п. {pt}")
    if sub:
        res, on2 = [], False
        for ln in out:
            m = re.match(r"^(\d+)\) ", ln)
            if m:
                if on2: break
                on2 = (m.group(1) == sub)
            if on2: res.append(ln)
        if not res: sys.exit(f"нет пп. {st} п. {pt} пп. {sub})")
        return res
    return out
def src_name(x):
    return "sources/nk/_оглавление.md" if x == "O" else f"sources/nk/st_{x:04d}.txt"
def lit(s):
    s = s.strip()[:110].replace("\\", " ").replace('"', '\\"')
    return '"' + s + '"'
for name, (a, p, s, b, q, r) in (SPEC.items() if '--l31' not in sys.argv else []):
    f = ROOT/f"lean/Certificates/{name}.lean"
    src = f.read_text(encoding="utf-8")
    head = src[:src.index("-/")+2]
    head = head.replace("Предметы выписки: 1 = предмет цели по тексту, 2 = предмет цели по смыслу, 0 = прочее. Выписка цели по тексту содержит только предмет 1.",
        f"Выписка цели по тексту: абзац и подпункты из {src_name(a)}; предмет по смыслу: начало абзаца из {src_name(b)}. Скрипт scripts/gen_smysl_vypiski.py.")
    t = para(a, p, s); m = para(b, q, r)
    body = ["", "set_option maxRecDepth 100000", "", "/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/",
            "def vypiska_celi_tekst : List String :=", "  [ " + ",\n    ".join(lit(x) for x in t[:6]) + " ]",
            "", "/-- Предмет цели по смыслу: начало нужного абзаца. -/", f"def predmet_smysl : String := {lit(m[0])}",
            "", "def predmet_tekst : String := " + lit(t[0]),
            "theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide",
            "/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/",
            "theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide",
            "/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/",
            "theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide", ""]
    f.write_text(head + "\n".join(body), encoding="utf-8")
    print(name, "ok", len(t), len(m))

# ---- Л3-1: четыре сертификата на уровне части (абзаца) и подпункта, а не первых 110 знаков пункта ----
def punkt(st, pt):
    return para(st, pt, None)
def start(x):
    return x.strip()[:110]
def write(name, head_lines, body):
    f = ROOT/f"lean/Certificates/{name}.lean"
    first = f.read_text(encoding="utf-8").split("\n", 1)[0]
    f.write_text(first + "\n" + "\n".join(head_lines) + "\n-/\nset_option maxRecDepth 100000\n" + "\n".join(body) + "\n", encoding="utf-8")
    print(name, "ok")
REEST = "Реестр: аудит 2. Источник: sources/nk/. Скрипт scripts/gen_smysl_vypiski.py (Л3-1). Проверка компиляции: на Mac владельца (NEED_SOURCES.md)."
def part_cert(name, norma, kuda_tekst, kuda_smysl, st, pt, i_text, i_smysl, fname):
    b = punkt(st, pt)
    assert start(b[i_text]) != start(b[i_smysl])
    head = [f"Норма: {norma}.", f"Куда ведёт текст: {kuda_tekst}.", f"Куда должна вести по смыслу: {kuda_smysl}.",
            f"Выписка цели по тексту: строка {i_text+1} пункта {pt} из sources/nk/{fname} (часть, на которую ведёт текст); предмет по смыслу: строка {i_smysl+1} того же пункта (абзац или подпункт). Строки берутся по частям, а не по первым 110 знакам пункта.", REEST]
    body = ["/-- Часть (абзац), на которую ведёт текст: начало строки. -/", f"def predmet_tekst : String := {lit(b[i_text])}",
            "/-- Часть (абзац или подпункт), на которую должна вести отсылка по смыслу. -/", f"def predmet_smysl : String := {lit(b[i_smysl])}",
            "/-- Выписка цели по тексту: сама часть, на которую ведёт текст. -/", "def vypiska_celi_tekst : List String := [predmet_tekst]",
            "theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide",
            "/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/",
            "theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide",
            "/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/",
            "theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide"]
    write(name, head, body)
def words(s):
    return [w for w in (x.strip(".,;:()«»\"") for x in s.split()) if w]
def wlist(ws):
    return "[" + ", ".join('"' + w.replace("\\", " ").replace('"', '\\"') + '"' for w in ws) + "]"
def gen_l31():
    b = punkt(278, "1")
    assert "частью второй настоящего пункта" in b[3] and "безвозмездно" in b[2] and "безвозмездно" not in b[1]
    part_cert("smysl_B3_32_278", "НК ст. 278 п. 1 часть четвёртая", "«частью второй настоящего пункта» (состав затрат на приобретение; случая безвозмездного получения не содержит; в казахском так же)",
              "часть третья настоящего пункта (актив ранее получен безвозмездно: стоимость по ст. 724 п. 2)", 278, "1", 1, 2, "st_0278.txt")
    b = punkt(729, "5"); c = punkt(724, "7")
    assert "предусмотренная частью первой настоящего пункта" in b[8] and "предусмотренная частью первой настоящего подпункта" in c[8]
    assert b[7].startswith("6) ") and c[7].startswith("6) ")
    part_cert("smysl_N_39_729", "НК ст. 729 п. 5 пп. 6) часть вторая (строка 9 пункта)", "«частью первой настоящего пункта» (определение корректировки, п. 5 часть первая)",
              "«частью первой настоящего подпункта» (пп. 6) списание требования; так же в ст. 724 п. 7 пп. 6))", 729, "5", 0, 7, "st_0729.txt")
    L = (ROOT/"sources/nk/st_0524.txt").read_text(encoding="utf-8").splitlines()[1:]
    full = " ".join(L)
    pos = full.index("пункте 1 указанной статьи")
    ws = words(full[:pos])
    st_idx = [i for i, w in enumerate(ws) if re.match(r"стат", w)]
    assert len(st_idx) == 1 and ws[st_idx[0]-1] == "настоящей" and "указанной" not in ws, ws
    head = ["Норма: НК ст. 524 п. 3.", "Куда ведёт текст: «пункте 1 указанной статьи»: слова «указанной статьи» вводятся без антецедента: в п. 1, 2 и в п. 3 до них статья названа один раз, только как «настоящей статьи» (п. 2), а слово «указанной» раньше не встречается (в казахском так же).",
            "Куда должна вести по смыслу: ст. 524 п. 1 («настоящей статьи», как в п. 2 той же статьи).",
            "Выписка: все слова ст. 524 (п. 1, п. 2 и п. 3) от начала до слов «указанной статьи» из sources/nk/st_0524.txt, без знаков препинания. Дефект: неопределённость, адресат «указанной статьи» не назван; по смыслу это сама ст. 524 (иных статей в тексте до этих слов нет), поэтому влияния на расчёт нет.", REEST]
    body = ["/-- Слова ст. 524 от начала статьи до слов «указанной статьи» (знаки препинания убраны). -/", "def slova_do_otsylki : List String :=", "  " + wlist(ws),
            "/-- Слово «статьи» до отсылки одно, и стоит оно после «настоящей»: иных статей не названо. -/",
            "theorem statya_odna_nastoyashchaya : (slova_do_otsylki.filter (fun w => decide (w = \"статьи\"))).length = 1 ∧ (\"настоящей\", \"статьи\") ∈ slova_do_otsylki.zip slova_do_otsylki.tail := by decide",
            "/-- Слово «указанной» до отсылки не встречается: антецедента нет. -/",
            "theorem ukazannoj_net_ranee : \"указанной\" ∉ slova_do_otsylki := by decide"]
    write("smysl_B3_3_524", head, body)
    b = punkt(479, "1")
    starts = [(int(re.match(r"^(\d+)\) ", x).group(1)), i) for i, x in enumerate(b) if re.match(r"^(\d+)\) ", x)]
    assert [n for n, _ in starts] == list(range(1, 19)), starts
    blocks = {}
    for k, (n, i) in enumerate(starts):
        j = starts[k+1][1] if k+1 < len(starts) else len(b)-3
        blocks[n] = " ".join(b[i:j])
    assert "указанным в настоящем пункте" in b[-2]
    nuzhn = [n for n in blocks if "товаросопроводительн" in blocks[n]]
    assert nuzhn == [13, 14, 15], nuzhn
    head = ["Норма: НК ст. 479 п. 1, абзац после пп. 18).", "Куда ведёт текст: «По товарам, указанным в настоящем пункте»: буквально все пп. 1)-18).",
            "Куда должна вести по смыслу: пп. 13)-15) (только в них есть «товаросопроводительные документы», вместо которых предоставляется подтверждение представительств; безвозмездный ввоз). Л3-1: прежнее «пп. 4)» неверно, у пп. 4) своё подтверждение в его же абзаце.",
            "Тип дефекта: цель по тексту шире цели по смыслу. Выписка: начала всех подпунктов 1)-18) из sources/nk/st_0479.txt; предметы по смыслу: начала пп. 13), 14), 15); лишние: остальные 15.", REEST]
    S = {n: start(b[i]) for n, i in starts}
    body = ["/-- Выписка цели по тексту: начала подпунктов 1)-18) (110 знаков). -/", "def vypiska_celi_tekst : List String :=", "  [ " + ",\n    ".join(lit(S[n]) for n in range(1, 19)) + " ]", "",
            "/-- Предметы по смыслу: начала пп. 13), 14), 15). -/", "def predmety_smysl : List String :=", "  [ " + ",\n    ".join(lit(S[n]) for n in (13, 14, 15)) + " ]", "",
            "/-- Лишние подпункты: начала остальных пятнадцати. -/", "def lishnie : List String :=", "  [ " + ",\n    ".join(lit(S[n]) for n in range(1, 19) if n not in (13, 14, 15)) + " ]", "",
            "/-- Все предметы по смыслу в выписке цели по тексту есть: цель по тексту охватывает нужное. -/",
            "theorem smysl_v_celi : ∀ x ∈ predmety_smysl, x ∈ vypiska_celi_tekst := by decide",
            "/-- И все лишние подпункты в ней тоже есть: цель по тексту шире цели по смыслу. -/",
            "theorem lishnie_v_celi : ∀ x ∈ lishnie, x ∈ vypiska_celi_tekst := by decide",
            "theorem lishnie_ne_smysl : ∀ x ∈ lishnie, x ∉ predmety_smysl := by decide",
            "theorem lishnih_pyatnadcat : lishnie.length = 15 ∧ vypiska_celi_tekst.length = 18 ∧ predmety_smysl.length = 3 := by decide"]
    write("smysl_B3_3_479", head, body)
if __name__ == "__main__" and "--l31" in sys.argv:
    gen_l31()
