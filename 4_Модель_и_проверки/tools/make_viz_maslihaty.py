"""Что решают маслихаты (PLAN4.md, 12.V8а): reports/v4/viz/maslihaty.svg (+ PNG).

Карта по областям с фактическими ставками маслихатов не строится: решений маслихатов нет в sources/
(NEED_SOURCES.md, запись о решениях по ст. 582, 602 п. 3, 6, 726), числа не придумываются.
Строится то, что есть в файлах: (1) коридор решения маслихата по каждой норме НК (множитель к базовой
ставке: мин и макс из data/results/v3_regiony_poln.csv), где предела нет в тексте, строка так и помечена;
(2) налог на одну квартиру 60 кв. м по категориям населённого пункта и ставка земли под жильём с коридором
+-50% (data/results/v3_regiony.csv, блоки flat60 и housing_land; различие между категориями устанавливает
сам кодекс, а не маслихат).
Запуск: python3 tools/make_viz_maslihaty.py [--png]
"""
import csv
import html
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "v4" / "viz"
BG, FG, MUTED = "#0d1117", "#c9d1d9", "#8b949e"


def esc(s):
    return html.escape(str(s), quote=True)


def num(v):
    """Число для подписи: до 3 значащих цифр, десятичная запятая (10.12.2026)."""
    return ("%.3g" % v).replace(".", ",")


def fl(v):
    v = (v or "").strip()
    return float(v) if v else None


def load():
    with open(ROOT / "data/results/v3_regiony_poln.csv", encoding="utf-8", newline="") as f:
        poln = list(csv.DictReader(f))
    with open(ROOT / "data/results/v3_regiony.csv", encoding="utf-8", newline="") as f:
        reg = list(csv.DictReader(f))
    return poln, reg


def build(poln, reg):
    W = 1800
    rows = [r for r in poln]
    rowh = 40
    top = 250
    H = top + rowh * len(rows) + 140
    flat = [r for r in reg if r["block"] == "flat60"]
    land = [r for r in reg if r["block"] == "housing_land"]
    out = []
    A = out.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="40" y="46" font-size="26" fill="%s" font-weight="bold">Что решают маслихаты: коридоры решений в Налоговом кодексе и цена одной квартиры по категориям</text>' % FG)
    # Г4-16: ст. 653 п. 2: ставки по ст. 655 с учётом решения маслихата «увеличиваются в два раза»: коридор ст. 655 x2
    f655 = [r for r in rows if r["статья"] == "655" and fl(r["мин"]) is not None]
    c653 = (2 * min(fl(r["мин"]) for r in f655), 2 * max(fl(r["макс"]) for r in f655)) if f655 else None

    def lim(r):
        if fl(r["мин"]) is not None:
            return fl(r["мин"]), fl(r["макс"])
        if r["статья"] == "653" and c653:
            return c653
        return None

    withlim = [r for r in rows if lim(r) is not None]
    nolim = [r for r in rows if lim(r) is None]
    widest = max(withlim, key=lambda r: lim(r)[1] / lim(r)[0])
    spread_flat = max(fl(r["tax"]) for r in flat) / min(fl(r["tax"]) for r in flat)
    cnt = [("норм с решением маслихата", len(rows)), ("с пределом в НК", len(withlim)), ("без числового предела в НК", len(nolim)),
           ("макс. разброс множителя, раз", round(lim(widest)[1] / lim(widest)[0])),
           ("квартира 60 кв. м: село и Алматы, раз", round(spread_flat))]
    cw = (W - 80) / len(cnt)
    for k, (lab, val) in enumerate(cnt):
        A('<text x="%.0f" y="104" font-size="32" fill="%s" font-weight="bold">%s</text>' % (40 + k * cw, FG, esc("{:,}".format(val).replace(",", " "))))
        A('<text x="%.0f" y="128" font-size="14" fill="%s">%s</text>' % (40 + k * cw, MUTED, esc(lab)))
    A('<text x="40" y="170" font-size="14" fill="#ffa657">Здесь только пределы, которые даёт сам кодекс; найденные решения маслихатов по регионам сведены отдельно, на карте решений.</text>')
    # панель 1: коридоры, ось множителя, логарифм от 1/30 до 10
    lo, hi = math.log10(1 / 40), math.log10(12)
    x0, x1 = 520, 1100

    def xm(v):
        return x0 + (math.log10(v) - lo) / (hi - lo) * (x1 - x0)

    A('<text x="40" y="%d" font-size="15" fill="%s" font-weight="bold">Коридор решения маслихата: множитель к базовой ставке (логарифмическая ось)</text>' % (top - 40, FG))
    for v in (1 / 30, 0.1, 0.5, 1, 2, 10):
        x = xm(v)
        A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s"/>' % (x, top - 20, x, top + rowh * len(rows) - 14, "#30363d" if v != 1 else "#8b949e"))
        A('<text x="%.1f" y="%d" font-size="11" fill="%s" text-anchor="middle">x%s</text>' % (x, top - 24, MUTED, "1/30" if v < 0.05 else num(v)))
    for i, r in enumerate(rows):
        y = top + i * rowh
        if i % 2 == 0:
            A('<rect x="30" y="%d" width="%d" height="%d" fill="#161b22"/>' % (y - 16, x1 - 20, rowh))
        title = "ст. %s %s: %s" % (r["статья"], r["пункт"], r["что_решает"])
        A('<text x="40" y="%d" font-size="11" fill="%s">%s</text>' % (y + 4, FG, esc(title[:74] + ("…" if len(title) > 74 else ""))))
        a, b = lim(r) or (None, None)
        if a is None:
            A('<rect x="%.1f" y="%d" width="%.1f" height="12" fill="%s" stroke="#ff6b81" stroke-dasharray="4 3"/>' % (x0, y - 4, x1 - x0, BG if i % 2 else "#161b22"))
            A('<text x="%.1f" y="%d" font-size="11" fill="#ff6b81" text-anchor="middle">%s</text>' % ((x0 + x1) / 2, y + 6, esc(r["пределы"][:48])))
        else:
            A('<rect x="%.1f" y="%d" width="%.1f" height="12" fill="#58a6ff" fill-opacity="0.85"/>' % (xm(a), y - 4, xm(b) - xm(a)))
            note = " (x2)" if r["статья"] == "653" else ""     # пояснение в подписи под рисунком: длинная метка заходила на правую панель
            A('<text x="%.1f" y="%d" font-size="11" fill="%s">x%s-x%s%s</text>' % (xm(b) + 6, y + 6, MUTED, "1/30" if abs(a - 1 / 30) < 1e-3 else num(a), num(b), esc(note)))
    # панель 2: квартира 60 кв. м по категориям
    px0 = 1180
    A('<text x="%d" y="%d" font-size="15" fill="%s" font-weight="bold">Налог на квартиру 60 кв. м по категории пункта, тг в год</text>' % (px0, top - 40, FG))
    mxt = max(fl(r["tax_luxury50"]) for r in flat)
    for i, r in enumerate(flat):
        y = top + i * 34
        A('<text x="%d" y="%d" font-size="11" fill="%s">%s</text>' % (px0, y - 4, MUTED, esc(r["region"])))
        w = fl(r["tax"]) / mxt * 260
        A('<rect x="%d" y="%d" width="%.1f" height="11" fill="#3fb950"/>' % (px0 + 230, y - 12, w))
        w2 = fl(r["tax_luxury50"]) / mxt * 260
        A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#ffffff" stroke-width="2"/>' % (px0 + 230 + w2, y - 15, px0 + 230 + w2, y + 1))
        A('<text x="%.1f" y="%d" font-size="11" fill="%s">%s / %s</text>' % (px0 + 230 + w2 + 6, y - 3, MUTED, esc("{:,.0f}".format(fl(r["tax"])).replace(",", " ")), esc("{:,.0f}".format(fl(r["tax_luxury50"])).replace(",", " "))))
    # панель 3: земля под жильём
    y3 = top + 7 * 34 + 70
    A('<text x="%d" y="%d" font-size="15" fill="%s" font-weight="bold">Земля под жильём: ставка, тг за кв. м, и коридор ±50 %% маслихата</text>' % (px0, y3 - 20, FG))
    mxl = max(fl(r["rate_max"]) for r in land)
    for i, r in enumerate(land):
        y = y3 + 10 + i * 34
        A('<text x="%d" y="%d" font-size="11" fill="%s">%s</text>' % (px0, y - 4, MUTED, esc(r["region"])))
        bx = px0 + 230
        A('<rect x="%.1f" y="%d" width="%.1f" height="11" fill="#ffa657" fill-opacity="0.35"/>' % (bx + fl(r["rate_min"]) / mxl * 260, y - 12, (fl(r["rate_max"]) - fl(r["rate_min"])) / mxl * 260))
        A('<rect x="%d" y="%d" width="%.1f" height="11" fill="#ffa657"/>' % (bx, y - 12, fl(r["rate"]) / mxl * 260))
        A('<text x="%.1f" y="%d" font-size="11" fill="%s">%s (%s-%s)</text>' % (bx + fl(r["rate_max"]) / mxl * 260 + 6, y - 3, MUTED, num(fl(r["rate"])), num(fl(r["rate_min"])), num(fl(r["rate_max"]))))
    y0 = H - 120
    A('<text x="40" y="%d" font-size="13" fill="%s">Слева: строка это норма НК, где решение отдано маслихату; полоса: допустимый множитель к базовой ставке (от x мин до x макс), красный пунктир: числового предела в тексте НК нет (вода, лес: ставки целиком у маслихата).</text>' % (y0, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Ст. 653 п. 2 (метка x2): ставки ст. 655 с решением маслихата увеличиваются в два раза, полоса это коридор ст. 655, умноженный на 2. Справа «стр.»: номер строки таблицы ст. 600 п. 2 (квартира) и ст. 602 п. 2 (земля).</text>' % (y0 + 20, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Справа: различие по категориям пункта задаёт сам кодекс (ст. 600, 602), маслихат добавляет коридор ±50 %% (оранжевая светлая полоса). Белая метка у квартиры: с коэффициентом роскоши до x1,5 (ст. 600 п. 8, максимум).</text>' % (y0 + 40, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Читать: одинаковые по закону субъекты платят в разных местах в разы разное: разницу по категориям пункта задаёт кодекс, маслихат сдвигает ставку в пределах полосы.</text>' % (y0 + 60, FG))
    A('</svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "maslihaty.svg").write_text("\n".join(out), encoding="utf-8")
    return dict(rows=len(rows), withlim=len(withlim), nolim=len(nolim), widest=widest["статья"], spread_flat=spread_flat)


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/maslihaty.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/maslihaty.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


def main():
    print(build(*load()))
    if "--png" in sys.argv:
        to_png()


if __name__ == "__main__":
    main()
