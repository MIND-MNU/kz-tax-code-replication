"""12.V8 (PLAN4.md): карта решений маслихатов по областям из docs/v4/maslihaty_model.csv.

Что строится: по каждой области число решений маслихатов со ставкой в тексте (строки «да» модели; строки «НЕТ»
не решения и не входят), разбивка по виду (726 - спецрежим по упрощённой декларации, zem - земельный налог,
imush - имущественные налоги) и значения «как в тексте» (поле «значение» модели, без пересчёта единиц: в одних
решениях это процент, в других множитель, поэтому их нельзя складывать).

Что НЕ строится: построчные ставки по населённым пунктам (это работа 12.V8б, исполнитель 5) и карта контуров областей
(файлов границ в sources/ нет). Г4-47: плата за земельные участки по Земельному кодексу и акты без ставки вынесены в docs/v4/maslihaty_vne_modeli.csv;
решений по имущественному налогу в модели нет (слой imush убран). Три нераспознанных решения (G25VD00338M, V25PD763714, V24CD867804)
в модели не стоят, их вывод в reports/v4/maslihaty_net_sverka.md.

Выход: docs/v4/maslihaty_karta.csv, reports/v4/viz/maslihaty_karta.svg (+ PNG с --png).
Запуск: python3 tools/make_karta_maslihaty.py [--png]
"""
import csv
import html
import subprocess
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "docs" / "v4" / "maslihaty_model.csv"
OUT_CSV = ROOT / "docs" / "v4" / "maslihaty_karta.csv"
OUT_DIR = ROOT / "reports" / "v4" / "viz"
VIDY = ["726", "zem"]
VID_NAZV = {"726": "упрощёнка (ст. 726)", "zem": "земля (ст. 582)"}

# Написание области в модели неодно: одна и та же область встречается с «область» и без него.
OBL = {
    "Восточно-Казахстанская область": "Восточно-Казахстанская",
    "Восточно-Казахстанская": "Восточно-Казахстанская",
    "Туркестанская": "Туркестанская",
    "Туркестанская область": "Туркестанская",
    "Северо-Казахстанская": "Северо-Казахстанская",
    "Северо-Казахстанская область": "Северо-Казахстанская",
    "Алматинская область": "Алматинская",
    "Абай": "Абай",
    "Жетісу": "Жетісу",
    "Актюбинская": "Актюбинская",
    "Атырауская": "Атырауская",
    "Костанайская": "Костанайская",
    "Мангистауская": "Мангистауская",
    "Павлодарская": "Павлодарская",
    "город Астана": "город Астана",
}


def esc(s):
    return html.escape(str(s), quote=True)


def load():
    with open(MODEL, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    dec = [r for r in rows if r["число_есть_в_тексте"].strip() == "да"]
    for r in dec:
        r["область_норм"] = OBL[r["область"].strip()]  # KeyError = новая область, это ошибка данных
    return rows, dec


def table(dec):
    cells = {}
    for r in dec:
        key = (r["область_норм"], r["вид"])
        cells.setdefault(key, {"n": 0, "znach": [], "ngr": set()})
        # Г4-60: решение считается один раз, даже если в модели на него несколько строк (ВКО zem: 16 зон одного решения)
        cells[key]["ngr"].add(r["ngr"])
        cells[key]["n"] = len(cells[key]["ngr"])
        v = r["значение"].strip()
        if v and v not in cells[key]["znach"]:
            cells[key]["znach"].append(v)
    regions = Counter(r["область_норм"] for r in dec)
    order = [k for k, _ in sorted(regions.items(), key=lambda kv: (-kv[1], kv[0]))]
    return cells, order


def write_csv(cells, order):
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["область", "вид", "решений", "значения как в тексте"])
        for reg in order:
            for vid in VIDY:
                c = cells.get((reg, vid))
                if c:
                    w.writerow([reg, vid, c["n"], "; ".join(c["znach"])])
    return OUT_CSV


def build(dec):
    cells, order = table(dec)
    write_csv(cells, order)
    W, rowh, top = 900, 34, 70
    H = top + rowh * (len(order) + 1) + 90
    x_reg, colw = 30, 150
    mx = max(c["n"] for c in cells.values())
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="sans-serif">' % (W, H, W, H)]
    # 10.12.2026: было width="100%%" (строка не форматировалась, фон не рисовался, светлый текст на прозрачном фоне)
    out.append('<rect width="%d" height="%d" fill="#0d1117"/>' % (W, H))
    out.append('<text x="30" y="36" font-size="18" fill="#c9d1d9">Решения маслихатов со ставкой по регионам, число решений</text>')
    x0 = x_reg + 230
    for j, vid in enumerate(VIDY):
        out.append('<text x="%d" y="%d" font-size="12" fill="#8b949e">%s</text>' % (x0 + j * colw, top - 12, esc(VID_NAZV[vid])))
    out.append('<text x="%d" y="%d" font-size="12" fill="#8b949e">всего</text>' % (x0 + 2 * colw, top - 12))
    for i, reg in enumerate(order):
        y = top + i * rowh
        out.append('<text x="%d" y="%d" font-size="13" fill="#c9d1d9">%s</text>' % (x_reg, y + 22, esc(reg)))
        tot = 0
        for j, vid in enumerate(VIDY):
            c = cells.get((reg, vid))
            n = c["n"] if c else 0
            tot += n
            alpha = 0.15 + 0.75 * n / mx if n else 0.0
            if n:
                out.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#ffa657" fill-opacity="%.2f"/>' % (x0 + j * colw, y, colw - 8, rowh - 6, alpha))
            # тёмный текст только на насыщенной ячейке; на бледной и пустой текст цвета подписей (читается и в светлом варианте)
            tc = "#0d1117" if alpha >= 0.5 else "#c9d1d9"
            out.append('<text x="%d" y="%d" font-size="13" fill="%s">%s</text>' % (x0 + j * colw + 8, y + 20, tc, n or "-"))
        out.append('<text x="%d" y="%d" font-size="13" fill="#c9d1d9">%d</text>' % (x0 + 2 * colw + 8, y + 22, tot))
    y_end = top + rowh * len(order) + 24
    out.append('<text x="30" y="%d" font-size="12" fill="#8b949e">Числа: решений с числом в тексте; ставки взяты как записаны в решениях, без пересчёта.</text>' % y_end)
    out.append('<text x="30" y="%d" font-size="12" fill="#8b949e">Прочерк: решение не найдено (не значит, что его нет). Не построено: ставки по населённым пунктам, контуры областей.</text>' % (y_end + 18))
    out.append("</svg>")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "maslihaty_karta.svg").write_text("\n".join(out), encoding="utf-8")
    return dict(total=len({r["ngr"] for r in dec}), regions=len(order), cells=cells, order=order)


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/maslihaty_karta.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/maslihaty_karta.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT_DIR)], check=True)


def main():
    _, dec = load()
    res = build(dec)
    print("решений:", res["total"], "областей:", res["regions"])
    if "--png" in sys.argv:
        to_png()


if __name__ == "__main__":
    main()
