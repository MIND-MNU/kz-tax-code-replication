"""Сертификаты смысловых отсылок для 12 строк Б3-101 п. 2 (docs/v3/tekst_smyslovye.csv). Шаблон как в gen_smysl_vypiski.py.
Н3.5-36 без сертификата: обе части внутри одного пункта ст. 122 п. 4 (часть вторая и часть четвёртая), выписка по пунктам их не различает."""
import re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = {
 # файл: (строка csv, норма, реестр, текст: ст, п, пп; смысл: ст, п, пп, ведёт по тексту, должна вести)
 # smysl_N_30_491 написан вручную по Б3-102 п. 6 (диапазон пп. 8)-10), слово «товар»); скриптом не перезаписывать
 "smysl_N2_4_11_758": ("Н2-4-11", "НК ст. 758 п. 3", "docs/v2/nahodki.md", (758, "7", None), (758, "3", None), "ст. 758 п. 7 ч. 1", "ст. 758 п. 3 ч. 2"),
 "smysl_N2_1_9_69": ("Н2.1-9", "НК ст. 69 п. 4", "docs/v2/nahodki.md", (357, "T", None), (363, "T", None), "ст. 357 (ставки КПН)", "ст. 363 (ставки ИПН)"),
 "smysl_N2_4_55_774": ("Н2-4-55", "НК ст. 774 п. 2 пп. 5)", "docs/v2/nahodki.md", (774, "5", None), (774, "6", None), "ст. 774 п. 5", "ст. 774 п. 6"),
 "smysl_N2_3_35_335": ("Н2.3-35", "НК ст. 335 п. 2", "docs/v2/nahodki.md", (335, "4", None), (335, "5", None), "ст. 335 п. 4", "ст. 335 п. 5"),
 "smysl_N2_2_1_523": ("Н2.2-1", "НК ст. 523 п. 2 пп. 6), п. 3 пп. 8), п. 4 пп. 7)", "docs/v2/nahodki.md", (166, "9", None), (166, "7", "3"), "ст. 166 п. 9", "ст. 166 п. 7 пп. 3)"),
 "smysl_N3_2_16_692": ("Н3.2-16", "НК ст. 692 п. 9 пп. 4) ч. 2", "docs/v3/nahodki.md", (439, "T", None), (440, "6", None), "ст. 439", "ст. 440 п. 6"),
 "smysl_N3_5_35_229": ("Н3.5-35", "НК ст. 229 п. 4", "docs/v3/nahodki.md", (229, "1", None), (229, "2", None), "ст. 229 п. 1", "ст. 229 п. 2, 3"),
 "smysl_N3_5_47_232": ("Н3.5-47", "НК ст. 232 п. 4 пп. 2)", "docs/v3/nahodki.md", (232, "3", None), (232, "2", None), "ст. 232 п. 3", "ст. 232 п. 2"),
 "smysl_N3_5_51_354": ("Н3.5-51", "НК ст. 354 п. 3 ч. 2", "docs/v3/nahodki.md", (683, "1", "1"), (684, "1", "1"), "ст. 683 п. 1 пп. 1)", "ст. 684 п. 1 пп. 1)"),
 "smysl_N3_2_33_422": ("Н3.2-33", "НК ст. 422 п. 5 ч. 2", "docs/v3/nahodki.md", (409, "T", None), (424, "T", None), "ст. 409", "ст. 424"),
 "smysl_N3_2_34_177": ("Н3.2-34", "НК ст. 177 п. 9 ч. 2", "docs/v3/nahodki.md", (48, "T", None), (51, "T", None), "ст. 48", "ст. 51"),
}
def para(st, pt, sub):
    lines = (ROOT/f"sources/nk/st_{st:04d}.txt").read_text(encoding="utf-8").splitlines()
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
def lit(s):
    s = s.strip()[:110].replace("\\", " ").replace('"', '\\"')
    return '"' + s + '"'
for name, (row, norma, reg, a, b, vedet, dolzhna) in SPEC.items():
    t = para(*a); m = para(*b)
    assert t[0].strip()[:110] != m[0].strip()[:110], name
    assert lit(m[0]) not in [lit(x) for x in t[:6]], name
    head = (f"/-! Сертификат смысловой отсылки (этап 11, Б3-101 п. 2, строка {row} в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.\n"
            f"Норма: {norma}.\nКуда ведёт текст: {vedet}.\nКуда должна вести по смыслу: {dolzhna}.\n"
            f"Выписка цели по тексту: абзац и подпункты из sources/nk/st_{a[0]:04d}.txt; предмет по смыслу: начало абзаца из sources/nk/st_{b[0]:04d}.txt. Скрипт scripts/gen_smysl_b3101.py.\n"
            f"Реестр: {reg}. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/\n")
    body = ["", "set_option maxRecDepth 100000", "", "/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/",
            "def vypiska_celi_tekst : List String :=", "  [ " + ",\n    ".join(lit(x) for x in t[:6]) + " ]",
            "", "/-- Предмет цели по смыслу: начало нужного абзаца. -/", f"def predmet_smysl : String := {lit(m[0])}",
            "", "def predmet_tekst : String := " + lit(t[0]),
            "theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide",
            "/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/",
            "theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide",
            "/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/",
            "theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide", ""]
    (ROOT/f"lean/Certificates/{name}.lean").write_text(head + "\n".join(body), encoding="utf-8")
    print(name, "ok", len(t), len(m))
