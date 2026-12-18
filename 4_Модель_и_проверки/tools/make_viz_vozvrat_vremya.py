"""Возврат НДС по времени (PLAN4.md, 12.V3): reports/v4/viz/vozvrat_vremya.svg (+ PNG).

Панель A: срок возврата по закону для экспортёра с нулевым оборотом не менее 70% (дней от конца квартала, подача в последний день срока декларации):
docs/v4/zerno/vozvrat_sroki_po_godam.csv (НК 2017 ст. 431, НК 2025 ст. 128), и упрощённый порядок; для сравнения РФ: заявительный порядок ст. 176.1 НК РФ, решение за 5 рабочих дней
(istochniki.csv, вторичный). Фактические сроки не опубликованы (12.1.1в), линии факта нет.
Панель B: остаток подтверждённого НДС к возврату, млрд тг (istochniki.csv, вторичный, оценки из выступлений в Сенате): 2023 около 600, 2024 около 600, 2025 около 600, на 15.06.2026 около 1 000.
Запуск: python3 tools/make_viz_vozvrat_vremya.py [--png]"""
import csv
import html
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "v4" / "viz"
BG, FG, MUTED = "#0d1117", "#c9d1d9", "#8b949e"
KEY = "дней от конца квартала (подача в последний день)"
STOCK = [("2023", 600), ("2024", 600), ("2025", 600), ("15.06.2026", 1000)]
RF_DAYS = 25 + 7


def law_days():
    rows = list(csv.DictReader(open(ROOT / "docs/v4/zerno/vozvrat_sroki_po_godam.csv", encoding="utf-8")))
    pick = {}
    for r in rows:
        if "нулевая ставка не менее 70%" in r["правило"] or r["правило"].startswith("тематическая проверка") and "заключение" not in r["правило"]:
            for y in _years(r["период"]):
                pick[y] = int(r[KEY])
    simp = {}
    for r in rows:
        if r["правило"].startswith("упрощённый"):
            for y in _years(r["период"]):
                simp[y] = min(simp.get(y, 999), int(r[KEY]))
    return pick, simp


def _years(p):
    if "-" in p:
        a, b = p.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(p)]


def build():
    law, simp = law_days()
    years = list(range(2018, 2027))
    W, H = 1200, 520
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Helvetica,Arial,sans-serif">' % (W, H), '<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG)]
    A = o.append
    A('<text x="40" y="38" font-size="22" fill="%s" font-weight="bold">Возврат НДС экспортёру: срок по закону и накопленный остаток</text>' % FG)
    A('<text x="40" y="64" font-size="14" fill="%s">Фактические сроки возврата по зерну не опубликованы (линии факта нет). Источники вторичные.</text>' % MUTED)
    A('<text x="40" y="100" font-size="13" fill="%s">A: срок по закону, дней от конца квартала (красное, нулевой оборот не менее 70%%)</text>' % FG)
    A('<text x="40" y="118" font-size="11" fill="%s">синяя точка: упрощённый порядок; жёлтый пунктир: РФ, заявительный порядок (допущение)</text>' % MUTED)
    x0, y0, bw, sc = 60, 130, 38, 0.8
    for i, y in enumerate(years):
        d = law[y]
        x = x0 + i * 62
        A('<rect x="%d" y="%.1f" width="%d" height="%.1f" fill="#d29922" opacity="0.0"/>' % (x, y0 + 260 - d * sc, bw, d * sc))
        A('<rect x="%d" y="%.1f" width="%d" height="%.1f" fill="#f85149"/>' % (x, y0 + 260 - d * sc, bw, d * sc))
        A('<text x="%d" y="%.1f" font-size="11" fill="%s">%d</text>' % (x + 4, y0 + 252 - d * sc, FG, d))
        A('<text x="%d" y="%d" font-size="11" fill="%s">%d</text>' % (x + 4, y0 + 278, MUTED, y))
        if y in simp:
            A('<circle cx="%d" cy="%.1f" r="5" fill="#58a6ff"/>' % (x + bw // 2, y0 + 260 - simp[y] * sc))
    A('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#d29922" stroke-width="2" stroke-dasharray="6 4"/>' % (x0 - 10, x0 + 9 * 62, y0 + 260 - RF_DAYS * sc, y0 + 260 - RF_DAYS * sc))
    # 10.12.2026: подпись стояла на столбце 2026 и наезжала на него; теперь справа от конца линии
    A('<text x="%d" y="%.1f" font-size="11" fill="#d29922">РФ около %d</text>' % (x0 + 9 * 62 + 6, y0 + 264 - RF_DAYS * sc, RF_DAYS))
    # 10.12.2026: заголовок панели B в одну строку обрезался справа; пояснение вынесено во вторую строку
    A('<text x="700" y="100" font-size="13" fill="%s">B: остаток подтверждённого НДС к возврату, млрд тг</text>' % FG)
    A('<text x="700" y="118" font-size="11" fill="%s">2023: недополучено экспортёрами, 485 компаний; 2026: остаток на 15.06</text>' % MUTED)
    for i, (lab, v) in enumerate(STOCK):
        y = 140 + i * 60
        A('<text x="700" y="%d" font-size="13" fill="%s">%s</text>' % (y + 20, FG, lab))
        A('<rect x="810" y="%d" width="%.1f" height="28" fill="#f85149"/>' % (y + 4, v * 0.25))
        A('<text x="%.1f" y="%d" font-size="12" fill="%s">около %s</text>' % (820 + v * 0.25, y + 24, FG, "{:,}".format(v).replace(",", " ")))
    A('<text x="700" y="400" font-size="11" fill="%s">Возвращено: 2023 429,7; 2024 около 1 200; 2025 1 354; план 2026 1 800 (млрд тг)</text>' % MUTED)
    A('</svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "vozvrat_vremya.svg").write_text("\n".join(o), encoding="utf-8")
    return {"law": law, "simp": simp, "stock": STOCK}


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/vozvrat_vremya.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/vozvrat_vremya.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


if __name__ == "__main__":
    print(build())
    if "--png" in sys.argv:
        to_png()
