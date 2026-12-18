"""Маршруты экспорта зерна (PLAN4.md, 12.V4): reports/v4/viz/marshruty_zerno.svg (+ PNG).

Источник чисел: nk/applied/zerno/transport.py (ROUTES; цены и тарифы допущения docs/v4/zerno/dopushcheniya.csv, поэтому «не сверен»).
Панель A: стоимость тонны у покупателя по звеньям (цена у элеватора + перевозка и перевалка), метка конкурента, красная часть: разрыв до цены конкурента = минимальная субсидия (тг/т).
Панель B: загрузка пропускной способности: база / предел; от 90 % и выше узкое место (рост ограничен пропускной способностью или спросом).
Запуск: python3 tools/make_viz_marshruty_zerno.py [--png]"""
import html
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from nk.applied.zerno.transport import ROUTES, min_subsidy_tg  # noqa: E402

OUT = ROOT / "reports" / "v4" / "viz"
BG, FG, MUTED = "#0d1117", "#c9d1d9", "#8b949e"
C_EL, C_FR, C_GAP, C_COMP, C_BASE, C_HOT = "#58a6ff", "#3fb950", "#f85149", "#d29922", "#58a6ff", "#f85149"


def esc(s):
    return html.escape(str(s), quote=True)


def stats():
    rows = []
    for r in ROUTES:
        rows.append(dict(name=r.name, el=r.elevator_usd, fr=r.freight_usd, comp=r.competitor_cif, gap=max(r.gap_usd, 0.0), sub=round(min_subsidy_tg(r)),
                         util=r.base_t / r.capacity_t, base=r.base_t, cap=r.capacity_t, subsidised=r.subsidised))
    return rows


def build():
    rows = stats()
    W, H = 1200, 150 + 62 * len(rows) + 90
    xl, xs = 330, 1.7                       # левая граница столбцов, пикселей на доллар
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Helvetica,Arial,sans-serif">' % (W, H),
           '<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG)]
    A = out.append
    hot = sum(1 for r in rows if r['util'] >= 0.9)
    A('<text x="40" y="38" font-size="22" fill="%s" font-weight="bold">Маршруты экспорта зерна: стоимость тонны у покупателя и узкие места</text>' % FG)
    A('<text x="40" y="64" font-size="14" fill="%s">Маршрутов %d, из них с минимальной субсидией больше 0: %d; с загрузкой 90 %% и выше: %d. Цены и тарифы приняты по допущениям.</text>'
      % (MUTED, len(rows), sum(1 for r in rows if r['sub'] > 0), hot))
    A('<text x="%d" y="96" font-size="13" fill="%s">A: долл. за тонну: цена у элеватора + перевозка; красное: разрыв до конкурента</text>' % (xl, FG))
    A('<text x="%d" y="96" font-size="13" fill="%s">B: загрузка (база / предел), т</text>' % (xl + 540, FG))
    for i, r in enumerate(rows):
        y = 120 + 62 * i
        name = r['name']
        if len(name) > 32 and ', ' in name:     # длинное имя маршрута в две строки, чтобы не заходило на столбец
            n1, n2 = name.split(', ', 1)
            A('<text x="40" y="%d" font-size="13" fill="%s">%s,</text>' % (y + 14, FG, esc(n1)))
            A('<text x="40" y="%d" font-size="13" fill="%s">%s</text>' % (y + 30, FG, esc(n2)))
            ys = y + 46
        else:
            A('<text x="40" y="%d" font-size="13" fill="%s">%s</text>' % (y + 20, FG, esc(name)))
            ys = y + 38
        A('<text x="40" y="%d" font-size="11" fill="%s">%s</text>' % (ys, MUTED, 'в программе субсидий' if r['subsidised'] else 'вне действующей программы'))
        x = xl
        A('<rect x="%.1f" y="%d" width="%.1f" height="26" fill="%s"/>' % (x, y + 6, r['el'] * xs, C_EL)); x += r['el'] * xs
        A('<rect x="%.1f" y="%d" width="%.1f" height="26" fill="%s"/>' % (x, y + 6, r['fr'] * xs, C_FR)); x += r['fr'] * xs
        if r['gap'] > 0:
            A('<rect x="%.1f" y="%d" width="%.1f" height="26" fill="%s"/>' % (x, y + 6, r['gap'] * xs, C_GAP))
        xc = xl + r['comp'] * xs
        A('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="3"/>' % (xc, xc, y, y + 38, C_COMP))
        A('<text x="%.1f" y="%d" font-size="11" fill="%s">%d + %d, конкурент %d; мин. субсидия %s тг/т</text>'
          % (xl, y + 52, MUTED, r['el'], r['fr'], r['comp'], f"{round(r['sub']):,}".replace(',', ' ')))
        bx, bw = xl + 540, 260
        A('<rect x="%d" y="%d" width="%d" height="14" fill="#21262d"/>' % (bx, y + 12, bw))
        A('<rect x="%d" y="%d" width="%.1f" height="14" fill="%s"/>' % (bx, y + 12, bw * min(r['util'], 1), C_HOT if r['util'] >= 0.9 else C_BASE))
        A('<text x="%d" y="%d" font-size="11" fill="%s">%.0f %% (%s из %s)%s</text>' % (bx, y + 40, FG, 100 * r['util'], f"{r['base']/1e3:,.0f}".replace(',', ' ') + ' тыс.',
          f"{r['cap']/1e3:,.0f}".replace(',', ' ') + ' тыс.', ' : узкое место' if r['util'] >= 0.9 else ''))
    yb = 120 + 62 * len(rows) + 10
    A('<text x="40" y="%d" font-size="13" fill="%s">Читать: синее и зелёное: цена у элеватора и перевозка до покупателя; жёлтая черта: цена конкурента у покупателя; красное: на сколько РК дороже (минимальная ставка субсидии).</text>' % (yb, FG))
    A('<text x="40" y="%d" font-size="13" fill="%s">Справа красная полоса: рост ограничен пропускной способностью или спросом, субсидия там оплачивает уже идущие тонны. Граничные очереди (Алтынколь) в предел не входят.</text>' % (yb + 22, FG))
    A('</svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "marshruty_zerno.svg").write_text("\n".join(out), encoding="utf-8")
    return dict(routes=len(rows), hot=hot)


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/marshruty_zerno.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/marshruty_zerno.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


if __name__ == "__main__":
    print(build())
    if "--png" in sys.argv:
        to_png()
