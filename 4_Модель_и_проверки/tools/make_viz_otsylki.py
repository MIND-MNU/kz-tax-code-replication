"""Карты отсылок по каждому налогу отдельно (PLAN4.md, 12.V1): reports/v4/viz/otsylki_<тема>.svg (+ PNG).

Чистый Python, SVG руками, без сети; стиль как у tools/make_karta.py (тёмный фон, счётчики сверху,
подпись внизу). Все числа из файлов репозитория (реестры docs/pokrytie.csv, docs/v2/pokrytie.csv,
связи docs/svyazi.csv, docs/v2/svyazi.csv, находки docs/*/nahodki.md); функции разбора берутся
из tools/make_karta.py, чтобы граф был тот же.

Подграф раздела: узел это статья НК (по оси x в порядке номеров), дуга над осью это отсылка
статьи к статье внутри раздела (полупрозрачная; число норм-источников на дугу даёт толщину),
размер узла: число входящих отсылок внутри раздела, кольцо: на статью есть находка (цвет: вид дефекта),
чёрточка вниз: отсылки статьи в другие разделы кодекса (длина: число), подпись: статьи с находками
или с максимумом входящих отсылок.
Запуск: python3 tools/make_viz_otsylki.py [--png]
"""
import collections
import html
import importlib.util
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "v4" / "viz"

_spec = importlib.util.spec_from_file_location("make_karta", ROOT / "tools" / "make_karta.py")
mk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mk)

BG, FG, MUTED = mk.BG, mk.FG, mk.MUTED
DEFECT_COLORS = mk.DEFECT_COLORS

# тема: (заголовок, диапазоны статей НК, цвет дуг). Диапазоны по оглавлению sources/nk/_оглавление.md.
THEMES = {
    "ipn": ("ИПН (раздел 6, главы 39-43)", [(360, 446)], "#58a6ff"),
    "kpn": ("КПН (раздел 5, главы 23-38)", [(233, 359)], "#3fb950"),
    "nds": ("НДС (раздел 7, главы 44-52)", [(447, 533)], "#d29922"),
    "social": ("Социальный налог (раздел 9, главы 56-58)", [(555, 562)], "#f778ba"),
    "specrezhimy": ("Спецрежимы (раздел 16, главы 76-79)", [(715, 733)], "#a371f7"),
    "imushestvennye": ("Имущественные налоги (разделы 10-13, главы 59-68)", [(563, 611)], "#79c0ff"),
    "ndpi": ("НДПИ и недропользование (разделы 17-19, главы 80-93)", [(734, 819)], "#ffa657"),
    "admin": ("Налоговое администрирование (разделы 1-3, главы 2-21)", [(36, 220)], "#7ee787"),
}

# чужие акты в реестре покрытия: номера статей не из НК
NOT_NK_CHAPTERS = ("ОСМС", "Соц. кодекс")


def esc(s):
    return html.escape(str(s), quote=True)


def in_ranges(a, ranges):
    return any(lo <= a <= hi for lo, hi in ranges)


def load_nk_graph():
    """нормы только НК и рёбра между ними (индексы в списке norms)."""
    norms = [n for n in mk.load_norms() if not n[1].startswith(NOT_NK_CHAPTERS)]
    edges, nlinks = mk.build_graph(norms)
    return norms, edges


def theme_data(key, norms, edges, finds):
    title, ranges, color = THEMES[key]
    arts = sorted({a for (w, ch, a, p, s) in norms if in_ranges(a, ranges)})
    aset = set(arts)
    chap = {}
    for (w, ch, a, p, s) in norms:
        if a in aset:
            chap.setdefault(a, ch)
    inner = collections.Counter()  # (a_src, a_dst) -> число норм-источников
    ext_out = collections.Counter()  # статья -> число отсылок в другие разделы
    ext_in = collections.Counter()  # статья -> число отсылок из других разделов
    for s, d in edges:
        sa, da = norms[s][2], norms[d][2]
        if sa in aset and da in aset:
            if sa != da:
                inner[(sa, da)] += 1
        elif sa in aset:
            ext_out[sa] += 1
        elif da in aset:
            ext_in[da] += 1
    indeg = collections.Counter()
    for (sa, da), v in inner.items():
        indeg[da] += 1
    nnorms = sum(1 for (w, ch, a, p, s) in norms if a in aset)
    fa = collections.defaultdict(list)  # статья -> [(id, вид)]
    ids = set()
    for fid, refs, kind, path in finds:
        hit = False
        for a, p in refs:
            if a in aset:
                fa[a].append((fid, kind))
                hit = True
        if hit:
            ids.add(fid)
    return dict(key=key, title=title, color=color, arts=arts, chap=chap, inner=inner, ext_out=ext_out,
                ext_in=ext_in, indeg=indeg, nnorms=nnorms, fa=fa, nfinds=len(ids))


def draw(t):
    arts = t["arts"]
    n = len(arts)
    W, H = 1800, 1000
    left, right = 80, W - 60
    axis = 640
    step = (right - left) / max(n - 1, 1)
    xs = {a: left + i * step for i, a in enumerate(arts)}
    inner = t["inner"]
    out = []
    A = out.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="40" y="46" font-size="26" fill="%s" font-weight="bold">Карта отсылок: %s</text>' % (FG, esc(t["title"])))
    ext_total = sum(t["ext_out"].values())
    cnt = [("статей", n), ("норм", t["nnorms"]), ("отсылок внутри", sum(inner.values())),
           ("отсылок наружу", ext_total), ("отсылок извне", sum(t["ext_in"].values())),
           ("находок", t["nfinds"])]
    cw = (W - 80) / len(cnt)
    for k, (lab, val) in enumerate(cnt):
        x = 40 + k * cw
        A('<text x="%.0f" y="104" font-size="32" fill="%s" font-weight="bold">%s</text>' % (x, FG, esc("{:,}".format(val).replace(",", " "))))
        A('<text x="%.0f" y="128" font-size="14" fill="%s">%s</text>' % (x, MUTED, esc(lab)))
    # полосы глав
    chs = []
    for a in arts:
        c = t["chap"][a]
        if not chs or chs[-1][0] != c:
            chs.append([c, a, a])
        else:
            chs[-1][2] = a
    for k, (c, a0, a1) in enumerate(chs):
        x0, x1 = xs[a0] - step / 2, xs[a1] + step / 2
        if k % 2 == 0:
            A('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#161b22"/>' % (x0, 160, x1 - x0, axis + 130 - 160))
        short = c.replace("Глава ", "гл. ").replace("Раздел ", "р. ")
        A('<text x="%.1f" y="%d" font-size="12" fill="%s" text-anchor="middle">%s</text>' % ((x0 + x1) / 2, axis + 128, MUTED, esc(short)))
    A('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#30363d"/>' % (left - 20, axis, right + 20, axis))
    # дуги над осью
    mxw = max(inner.values()) if inner else 1
    maxspan = max((abs(xs[s] - xs[d]) for (s, d) in inner), default=1)
    A('<g fill="none" stroke="%s">' % t["color"])
    for (s, d), v in sorted(inner.items()):
        x1, x2 = xs[s], xs[d]
        r = abs(x2 - x1) / 2
        h = min(r, 430) if maxspan > 860 else r
        A('<path d="M %.1f %d A %.1f %.1f 0 0 %d %.1f %d" stroke-width="%.2f" opacity="0.22"/>'
          % (x1, axis, r, h, 1 if x2 > x1 else 0, x2, axis, 0.5 + 1.6 * (v / mxw) ** 0.5))
    A('</g>')
    # отсылки наружу: чёрточки вниз
    mxe = max(t["ext_out"].values()) if t["ext_out"] else 1
    A('<g stroke="#8b949e" stroke-width="1.2" opacity="0.65">')
    for a, v in sorted(t["ext_out"].items()):
        L = 6 + 60 * (v / mxe)
        A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%.1f"/>' % (xs[a], axis + 4, xs[a], axis + 4 + L))
    A('</g>')
    # узлы
    def rad(a):
        return 2.2 + min(t["indeg"][a], 30) ** 0.5 * 1.5

    A('<g fill="%s" fill-opacity="0.9">' % t["color"])
    for a in arts:
        A('<circle cx="%.1f" cy="%d" r="%.2f"><title>ст. %d, входящих: %d</title></circle>' % (xs[a], axis, rad(a), a, t["indeg"][a]))
    A('</g>')
    # кольца находок: несколько находок на статью дают кольца разного радиуса
    ringed = collections.Counter()
    for a in arts:
        seen = []
        for fid, kind in sorted(t["fa"].get(a, [])):
            if (fid, kind) in seen:
                continue
            seen.append((fid, kind))
        for j, (fid, kind) in enumerate(seen[:4]):
            ringed[kind] += 1
            A('<circle cx="%.1f" cy="%d" r="%.1f" fill="none" stroke="%s" stroke-width="1.6"><title>%s: ст. %d</title></circle>'
              % (xs[a], axis, rad(a) + 3.5 + 3.2 * j, DEFECT_COLORS[kind], esc(fid), a))
    # подписи статей: с находками или максимумом входящих
    lab = set(a for a in arts if t["fa"].get(a))
    lab |= {a for a, _ in t["indeg"].most_common(6)}
    last_x = -1e9
    row = 0
    for a in sorted(lab):
        x = xs[a]
        if x - last_x < 22:
            row = (row + 1) % 3
        else:
            row = 0
        last_x = x
        yy = axis + 150 + row * 14
        A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#30363d" stroke-width="0.6"/>' % (x, axis + 10, x, yy - 10))
        A('<text x="%.1f" y="%d" font-size="10" fill="%s" text-anchor="middle">%d</text>' % (x, yy, FG, a))
    # подписи
    y0 = H - 128
    A('<text x="40" y="%d" font-size="13" fill="%s">Узел: статья НК (по порядку номеров, главы чередуют фон). Размер: число статей раздела, ссылающихся на неё. '
      'Дуга: отсылка статьи к статье внутри раздела (толщина: число норм-источников).</text>' % (y0, MUTED))
    A('<text x="%d" y="%d" font-size="13" fill="%s">Серая чёрточка вниз: отсылки статьи в другие разделы (длина: число). '
      'Кольцо: на статью есть находка, цвет: вид дефекта; подписаны статьи с находками и шесть самых цитируемых.</text>' % (40, y0 + 20, MUTED))
    lx = 40
    for k, color in DEFECT_COLORS.items():
        A('<circle cx="%d" cy="%d" r="5" fill="none" stroke="%s" stroke-width="1.5"/>' % (lx + 5, y0 + 42, color))
        A('<text x="%d" y="%d" font-size="12" fill="%s">%s (%d)</text>' % (lx + 14, y0 + 46, MUTED, esc(k), ringed[k]))
        lx += 20 + 8 * (len(k) + 5)
    top = ", ".join("ст. %d (%d)" % (a, v) for a, v in t["indeg"].most_common(5)) or "нет"
    A('<text x="40" y="%d" font-size="13" fill="%s">Самые цитируемые внутри раздела: %s.</text>' % (y0 + 72, FG, esc(top)))
    A('<text x="40" y="%d" font-size="11" fill="%s">Скрипт tools/make_viz_otsylki.py; числа из docs/pokrytie.csv, docs/v2/pokrytie.csv, docs/svyazi.csv, docs/v2/svyazi.csv, docs/*/nahodki.md (граф как в tools/make_karta.py).</text>' % (H - 8, MUTED))
    A('</svg>')
    path = OUT / ("otsylki_%s.svg" % t["key"])
    path.write_text("\n".join(out), encoding="utf-8")
    stats = dict(key=t["key"], arts=n, norms=t["nnorms"], inner=sum(inner.values()), ext_out=ext_total,
                 ext_in=sum(t["ext_in"].values()), finds=t["nfinds"], rings=sum(ringed.values()))
    return stats


def to_png(keys):
    import subprocess
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "for(const n of JSON.parse(process.argv[2])){const p=process.argv[1]+'/'+n+'.svg';"
        "const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/'+n+'.png'});await pg.close();}"
        "await b.close();})()"
    )
    import json
    subprocess.run(["node", "-e", js, str(OUT), json.dumps(["otsylki_" + k for k in keys])], check=True)


def build_all():
    OUT.mkdir(parents=True, exist_ok=True)
    norms, edges = load_nk_graph()
    finds = mk.load_findings()
    res = []
    for key in THEMES:
        res.append(draw(theme_data(key, norms, edges, finds)))
    return res


def main():
    res = build_all()
    for r in res:
        print(r)
    if "--png" in sys.argv:
        to_png(list(THEMES))


if __name__ == "__main__":
    main()
