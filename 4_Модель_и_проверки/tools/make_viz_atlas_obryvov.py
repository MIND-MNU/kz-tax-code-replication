"""Атлас обрывов (PLAN4.md, 12.V6): reports/v4/viz/atlas_obryvov.svg (+ PNG).

Все находки-обрывы кодекса по налогам: +1 тг дохода, базы или одного дня даёт больше +1 тг налога.
Источники: data/results/v3_karta_obryvov_perepis.csv (перепись находок с обрывом, пункт 11.46),
data/results/v3_karta_obryvov.csv (носители у порога в популяции), нормы из блоков «Норма:» файлов
docs/nahodki.md, docs/v2/nahodki.md, docs/v3/nahodki.md (разбор tools/make_karta.py). Налог определяется по
первой статье находки вне общей части и переходных положений (диапазоны статей по оглавлению). Числа из файлов, не руками.
Строка: налог; точка: одна находка-обрыв (по порядку статьи); цвет: подвид (у порога, иной обрыв, в тексте);
пустая точка: порог вне видов популяции или признака в популяции нет; пунктирное кольцо: тип снят позднейшей
правкой; размер заполненной точки: число носителей ровно у порога (домохозяйства плюс субъекты).
Запуск: python3 tools/make_viz_atlas_obryvov.py [--png]
"""
import csv
import html
import importlib.util
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "v4" / "viz"
_spec = importlib.util.spec_from_file_location("make_karta", ROOT / "tools" / "make_karta.py")
mk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mk)
BG, FG, MUTED = mk.BG, mk.FG, mk.MUTED

# налог по диапазону статей НК (оглавление sources/nk/_оглавление.md)
TAXES = [
    ("Общая часть и администрирование", 1, 220),
    ("Общие положения по доходам", 221, 232),
    ("КПН", 233, 359),
    ("ИПН", 360, 446),
    ("НДС", 447, 533),
    ("Акцизы", 534, 554),
    ("Социальный налог", 555, 562),
    ("Транспортный налог", 563, 569),
    ("Земельный налог", 570, 587),
    ("Налог на имущество", 588, 604),
    ("Игорный бизнес", 605, 611),
    ("Сборы, платы, пошлина", 612, 678),
    ("Нерезиденты", 679, 714),
    ("Спецрежимы", 715, 733),
    ("Преференции и недропользование", 734, 819),
    ("Единый платёж и эл. торговля", 820, 827),
    ("Переходные положения", 828, 848),
]
GENERIC = ("Общая часть и администрирование", "Переходные положения")
SUBCOL = {"у порога": "#ff6b81", "иной обрыв": "#d29922", "в тексте": "#58a6ff"}


def esc(s):
    return html.escape(str(s), quote=True)


def tax_of(art):
    for name, lo, hi in TAXES:
        if lo <= art <= hi:
            return name
    return "не определён"


def load():
    refs = {}
    for fid, rr, kind, path in mk.load_findings(with_snyatye=True):   # Е4-29 п. 3: нормы и у снятых (перепись их не отсеивает)
        refs[fid.rstrip(".")] = rr
    with open(ROOT / "data/results/v3_karta_obryvov_perepis.csv", encoding="utf-8", newline="") as f:
        per = list(csv.DictReader(f))
    with open(ROOT / "data/results/v3_karta_obryvov.csv", encoding="utf-8", newline="") as f:
        car = list(csv.DictReader(f))
    carriers = defaultdict(int)
    for r in car:
        n = int(r["carriers_exact_hh"] or 0) + int(r["carriers_exact_subj"] or 0)
        for fid in re.split(r",\s*", r["id"]):
            fid = re.sub(r"\s*\(.*?\)", "", fid).strip()
            carriers[fid] += n
    items = []
    for r in per:
        rr = refs.get(r["id"]) or []
        arts = [a for a, _ in rr]
        # налог по первой статье, не относящейся к общей части и переходным положениям; иначе по первой
        art = next((a for a in arts if tax_of(a) not in GENERIC), arts[0] if arts else None)
        if art is None:
            m = re.search(r"ст\.\s*(\d+)", r["title"])
            art = int(m.group(1)) if m else None
        items.append(dict(id=r["id"], art=art, tax=tax_of(art) if art else "не определён", sub=r["subtype"],
                          out=r["out_of_population"] == "True", removed=r["type_removed"] == "True",
                          carriers=carriers.get(r["id"], 0)))
    return items


def build(items):
    groups = defaultdict(list)
    for it in items:
        groups[it["tax"]].append(it)
    order = [n for n, _, _ in TAXES if n in groups] + [n for n in groups if n not in {t[0] for t in TAXES}]
    order.sort(key=lambda n: -len(groups[n]))
    rowh = 74
    top = 200
    H = top + rowh * len(order) + 150
    W = 1800
    out = []
    A = out.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="40" y="46" font-size="26" fill="%s" font-weight="bold">Атлас обрывов Налогового кодекса РК 2025: где +1 тг даёт больше +1 тг налога</text>' % FG)
    inpop = sum(1 for i in items if not i["out"])
    cnt = [("находок-обрывов", len(items)), ("видов налога", len(order)), ("с носителями в модели", inpop),
           ("вне видов популяции", len(items) - inpop), ("носителей у порогов (сумма по порогам)", sum(i["carriers"] for i in items))]
    cw = (W - 80) / len(cnt)
    for k, (lab, val) in enumerate(cnt):
        A('<text x="%.0f" y="104" font-size="32" fill="%s" font-weight="bold">%s</text>' % (40 + k * cw, FG, esc("{:,}".format(val).replace(",", " "))))
        A('<text x="%.0f" y="128" font-size="14" fill="%s">%s</text>' % (40 + k * cw, MUTED, esc(lab)))
    lx = 40
    for k, c in SUBCOL.items():
        n = sum(1 for i in items if i["sub"] == k)
        A('<circle cx="%d" cy="164" r="6" fill="%s"/>' % (lx + 6, c))
        A('<text x="%d" y="168" font-size="13" fill="%s">%s (%d)</text>' % (lx + 18, MUTED, esc(k), n))
        lx += 190
    A('<circle cx="%d" cy="164" r="6" fill="none" stroke="#c9d1d9" stroke-width="1.5"/>' % (lx + 6))
    A('<text x="%d" y="168" font-size="13" fill="%s">пустая: вне популяции (%d)</text>' % (lx + 18, MUTED, len(items) - inpop))
    lx += 250
    A('<circle cx="%d" cy="164" r="8" fill="none" stroke="#c9d1d9" stroke-width="1" stroke-dasharray="2 2"/>' % (lx + 6))
    A('<text x="%d" y="168" font-size="13" fill="%s">тип снят (%d)</text>' % (lx + 20, MUTED, sum(1 for i in items if i["removed"])))
    xl, xr = 390, W - 50
    for r, name in enumerate(order):
        y = top + r * rowh + 28
        its = sorted(groups[name], key=lambda i: (i["art"] or 0, i["id"]))
        if r % 2 == 0:
            A('<rect x="30" y="%d" width="%d" height="%d" fill="#161b22"/>' % (y - 34, W - 60, rowh))
        A('<text x="40" y="%d" font-size="15" fill="%s" font-weight="bold">%s</text>' % (y + 4, FG, esc(name)))
        A('<text x="40" y="%d" font-size="12" fill="%s">%d обрыв(ов), без носителей: %d</text>'
          % (y + 22, MUTED, len(its), sum(1 for i in its if i["carriers"] == 0)))
        stepx = min(72.0, (xr - xl) / max(len(its), 1))
        for j, i in enumerate(its):
            cx = xl + 20 + j * stepx
            rad = 5 + min(math.sqrt(i["carriers"]) * 0.45, 12) if i["carriers"] else 5
            col = SUBCOL.get(i["sub"], "#c9d1d9")
            if i["out"]:
                A('<circle cx="%.1f" cy="%d" r="%.1f" fill="none" stroke="%s" stroke-width="1.8"><title>%s</title></circle>' % (cx, y, rad, col, esc(i["id"])))
            else:
                A('<circle cx="%.1f" cy="%d" r="%.1f" fill="%s" fill-opacity="0.85"><title>%s: носителей %d</title></circle>' % (cx, y, rad, col, esc(i["id"]), i["carriers"]))
            if i["removed"]:
                A('<circle cx="%.1f" cy="%d" r="%.1f" fill="none" stroke="#c9d1d9" stroke-width="1" stroke-dasharray="2 2"/>' % (cx, y, rad + 3.5))
            A('<text x="%.1f" y="%d" font-size="9" fill="%s" text-anchor="middle">%s</text>' % (cx, y + 24 if j % 2 == 0 else y + 34, MUTED, esc(i["id"])))
    y0 = H - 112
    A('<text x="40" y="%d" font-size="13" fill="%s">Строка: налог по первой статье находки вне общей части и переходных положений. Точка: одна находка-обрыв (слева направо по номеру статьи), подпись: номер находки (docs/nahodki.md, docs/v2/nahodki.md, docs/v3/nahodki.md).</text>' % (y0, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Цвет: подвид (у порога: скачок на пороге; иной обрыв: у режима, во времени; в тексте: слово «обрыв» только в тексте находки). '
      'Размер: число носителей ровно у порога в синтетической популяции.</text>' % (y0 + 20, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Пустая точка не значит «обрыва нет»: у порога нет носителей или признака нет в популяции (граница модели, не результат о норме). Не все обрывы дают скачок в тенге: часть это обрыв во времени или режима.</text>' % (y0 + 40, FG))
    A('<text x="40" y="%d" font-size="11" fill="%s">Скрипт tools/make_viz_atlas_obryvov.py; data/results/v3_karta_obryvov_perepis.csv, v3_karta_obryvov.csv, docs/*/nahodki.md. Ярлыки и размеры скачков: reports/v3/karta_obryvov.md.</text>' % (H - 8, MUTED))
    A('</svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "atlas_obryvov.svg").write_text("\n".join(out), encoding="utf-8")
    return dict(items=len(items), taxes=len(order), inpop=inpop, per_tax={n: len(groups[n]) for n in order})


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/atlas_obryvov.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/atlas_obryvov.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


def main():
    print(build(load()))
    if "--png" in sys.argv:
        to_png()


if __name__ == "__main__":
    main()
