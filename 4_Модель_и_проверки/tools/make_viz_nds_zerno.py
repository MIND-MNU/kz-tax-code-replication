"""Цепочка НДС по трём сделкам с зерном (PLAN4.md, 12.V2): reports/v4/viz/nds_zerno.svg (+ PNG).

Источник чисел: nk/applied/zerno/vat_chain.py (ядро nk/; допущения docs/v4/zerno/dopushcheniya_nds.csv, вывод «не сверен»).
Панель A: по сделкам (1 хозяйство экспортирует, 2 через трейдера, 3 мука) на тонну: НДС в зачёте экспортёра, из него к возврату (зелёный) и остаётся затратой (красный).
Панель B: сделка 2: кто что получает от НДС в цене тонны (хозяйство, трейдер, бюджет), сумма 0.
Запуск: python3 tools/make_viz_nds_zerno.py [--png]"""
import html
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from nk.applied.zerno.vat_chain import Chain, deal1_farm_exports, deal2_via_trader, deal3_processor, deal2_transfers  # noqa: E402

OUT = ROOT / "reports" / "v4" / "viz"
BG, FG, MUTED = "#0d1117", "#c9d1d9", "#8b949e"
C_OK, C_LOSS, C_BUD, C_NEU = "#3fb950", "#f85149", "#58a6ff", "#8b949e"


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(v):
    return f"{round(v):,}".replace(",", " ")


def stats():
    c = Chain()
    d = [("1 хозяйство экспортирует", "тг на тонну зерна", deal1_farm_exports('oyr_vat', c)),
         ("2 хозяйство - трейдер - экспорт", "тг на тонну зерна", deal2_via_trader('oyr_vat', c)),
         ("3 мука, чтение А ст. 484", "тг на тонну муки", deal3_processor('oyr_vat', Chain(reading_484_processor='A'))),
         ("3 мука, чтение Б ст. 484", "тг на тонну муки", deal3_processor('oyr_vat', Chain(reading_484_processor='B')))]
    return d, deal2_transfers(c)


def build():
    rows, tr = stats()
    W, H = 1200, 560
    A_ = []
    A = A_.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Helvetica,Arial,sans-serif">' % (W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="40" y="38" font-size="22" fill="%s" font-weight="bold">НДС в цепочке экспорта зерна и муки: что возвращается и что остаётся затратой</text>' % FG)
    A('<text x="40" y="64" font-size="14" fill="%s">Хозяйство на общем порядке, на учёте по НДС; цена 100 000 тг/т без НДС.</text>' % MUTED)
    A('<text x="40" y="100" font-size="13" fill="%s">A: входной НДС экспортёра на тонну: зелёное к возврату, красное остаётся затратой (уменьшение 80%%, ст. 484)</text>' % FG)
    scale = 0.016
    for i, (name, unit, r) in enumerate(rows):
        y = 120 + 56 * i
        inn, back = r['входной_НДС_экспортёра'], r['к_возврату']
        A('<text x="40" y="%d" font-size="13" fill="%s">%s</text>' % (y + 20, FG, esc(name)))
        A('<text x="40" y="%d" font-size="11" fill="%s">%s</text>' % (y + 38, MUTED, esc(unit)))
        A('<rect x="330" y="%d" width="%.1f" height="26" fill="%s"/>' % (y + 6, back * scale, C_OK))
        A('<rect x="%.1f" y="%d" width="%.1f" height="26" fill="%s"/>' % (330 + back * scale, y + 6, (inn - back) * scale, C_LOSS))
        A('<text x="%.1f" y="%d" font-size="12" fill="%s">к возврату %s, остаётся затратой %s, входной НДС %s</text>' % (330 + inn * scale + 10, y + 24, FG, fmt(back), fmt(inn - back), fmt(inn)))
    y0 = 120 + 56 * len(rows) + 50
    A('<text x="40" y="%d" font-size="13" fill="%s">B: сделка 2, НДС в цене тонны 16 000: кто что получает, тг/т (сумма 0)</text>' % (y0, FG))
    items = [("хозяйство (доп. зачёт ст. 490 п. 4)", tr['хозяйство'], C_OK), ("трейдер", tr['трейдер'], C_LOSS), ("бюджет", tr['бюджет'], C_BUD)]
    x0 = 700
    for i, (n, v, col) in enumerate(items):
        y = y0 + 20 + 40 * i
        A('<text x="40" y="%d" font-size="13" fill="%s">%s</text>' % (y + 18, FG, esc(n)))
        w = abs(v) * 0.02
        x = x0 if v >= 0 else x0 - w
        A('<rect x="%.1f" y="%d" width="%.1f" height="24" fill="%s"/>' % (x, y, w, col))
        A('<text x="%.1f" y="%d" font-size="12" fill="%s">%s</text>' % ((x0 + w + 8) if v >= 0 else (x0 + 8), y + 17, FG, fmt(v)))
    A('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="%s"/>' % (x0, x0, y0 + 12, y0 + 150, MUTED))
    A('</svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "nds_zerno.svg").write_text("\n".join(A_), encoding="utf-8")
    return {"rows": [(n, r['входной_НДС_экспортёра'], r['к_возврату']) for n, _, r in rows], "transfers": tr}


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/nds_zerno.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/nds_zerno.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


if __name__ == "__main__":
    print(build())
    if "--png" in sys.argv:
        to_png()
