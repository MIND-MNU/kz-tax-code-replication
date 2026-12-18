"""Нагрузка по видам субъектов (PLAN4.md, 12.V5): reports/v4/viz/nagruzka_subekty.svg (+ PNG).

Источники: data/results/v3_nagruzka.csv (3 200 домохозяйств и 1 800 хозяйствующих субъектов, нагрузка
из ядра nk/), data/results/v3_predelnye.csv (шаг 1 тг: обрыв, если налог растёт больше чем на 1 тг при
+1 тг дохода), data/results/threshold_jumps.csv (пороги). Числа из файлов, не руками.
Две панели с общей осью x (годовой доход, логарифм): сверху субъекты (цвет: режим), снизу домохозяйства
(цвет: тип семьи из archetype). Ось y: прямая налоговая нагрузка, доля дохода (без НДС потребления),
обрезана на 100 %; обрезанные точки стоят на верхней кромке и посчитаны в подписи.
Кольцо: на этом субъекте +1 тг дохода даёт больше +1 тг налога (обрыв). Вертикальная линия: порог из threshold_jumps.csv.
Запуск: python3 tools/make_viz_nagruzka.py [--png]
"""
import csv
import html
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "v4" / "viz"
BG, FG, MUTED = "#0d1117", "#c9d1d9", "#8b949e"
PAL = ["#58a6ff", "#3fb950", "#d29922", "#f778ba", "#a371f7", "#ffa657", "#39c5cf", "#ff7b72", "#c9d1d9", "#e3b341", "#8957e5", "#2ea043", "#db6d28"]
YCAP = 1.0


def esc(s):
    return html.escape(str(s), quote=True)


def num(v):
    return float(v) if v not in ("", None) else None


def load():
    with open(ROOT / "data/results/v3_nagruzka.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    cliffs = {}
    with open(ROOT / "data/results/v3_predelnye.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["step"] == "1_tg" and num(r["marginal"]) is not None and num(r["marginal"]) > 1:
                cliffs[(r["kind"], r["id"])] = (num(r["base_income"]), r["top_component"])
    with open(ROOT / "data/results/threshold_jumps.csv", encoding="utf-8", newline="") as f:
        thr = []
        for r in csv.DictReader(f):
            v = num(r["value"])
            # Г4-15: порог в месяц (имя «month» или «в месяц» в примечании) пересчитан в год: ось рисунка годовая
            if v is not None and ("month" in r["threshold"] or "в месяц" in r["note"]):
                v *= 12
            thr.append((v, r["threshold"], r["note"]))
    return rows, cliffs, thr


def ring_clusters(cliffs):
    """Г4-15 п. 2: линии обрывов берутся из самих колец: годовой доход, на котором стоят кольца, и главная составляющая скачка."""
    cl = {}
    for (kind, uid), (base, comp) in cliffs.items():
        key = (round(base), comp)
        cl.setdefault(key, []).append((kind, uid))
    return cl


NAZV_SUBJ = {"too_general_large": "ТОО общ., крупное", "too_general_medium": "ТОО общ., среднее",
             "too_general_small": "ТОО общ., малое", "too_simplified": "ТОО, упрощённая", "ip_general": "ИП, общий режим",
             "ip_simplified": "ИП, упрощённая", "farm": "КФХ", "self_employed": "самозанятый"}
NAZV_HH = {"base": "основная выборка", "spouses_regimes": "супруги в разных режимах", "large_family": "многодетная семья",
           "pensioner_worker": "пенсионер и работник", "ip_plus_hire": "ИП и работа по найму",
           "self_employed_threshold": "самозанятый у предела", "many_assets": "много имущества",
           "dividends_owner": "получатель дивидендов", "nonresident": "нерезидент", "disability": "инвалидность",
           "student": "студент", "threshold_income": "доход у порога", "property_sale_term": "продажа имущества, срок владения"}


def xmap(v, lo, hi, x0, x1):
    return x0 + (math.log10(v) - lo) / (hi - lo) * (x1 - x0)


def build(rows, cliffs, thr):
    subj = [r for r in rows if r["kind"] == "subj"]
    hh = [r for r in rows if r["kind"] == "hh"]
    pos = [num(r["econ_income"]) for r in rows if num(r["econ_income"]) and num(r["econ_income"]) > 0]
    lo, hi = math.floor(math.log10(min(pos))), math.ceil(math.log10(max(pos)))
    W, H = 1800, 1300
    x0, x1 = 120, W - 60
    out = []
    A = out.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="40" y="46" font-size="26" fill="%s" font-weight="bold">Нагрузка по видам субъектов: 1 800 субъектов и 3 200 домохозяйств синтетической популяции</text>' % FG)
    scliff = sum(1 for r in subj if ("subj", r["id"]) in cliffs)
    hcliff = sum(1 for r in hh if ("hh", r["id"]) in cliffs)
    cnt = [("субъектов", len(subj)), ("домохозяйств", len(hh)), ("видов режима", len({r["unit_type"] for r in subj})),
           ("субъектов с обрывом +1 тг", scliff), ("домохозяйств с обрывом +1 тг", hcliff)]
    cw = (W - 80) / len(cnt)
    for k, (lab, val) in enumerate(cnt):
        A('<text x="%.0f" y="104" font-size="32" fill="%s" font-weight="bold">%s</text>' % (40 + k * cw, FG, esc("{:,}".format(val).replace(",", " "))))
        A('<text x="%.0f" y="128" font-size="14" fill="%s">%s</text>' % (40 + k * cw, MUTED, esc(lab)))
    stats = dict(subj=len(subj), hh=len(hh), scliff=scliff, hcliff=hcliff)

    clusters = ring_clusters(cliffs)

    def panel(title, data, ytop, ybot, keyf, tag):
        A('<text x="40" y="%d" font-size="16" fill="%s" font-weight="bold">%s</text>' % (ytop - 14, FG, esc(title)))
        for g in (0, 0.25, 0.5, 0.75, 1.0):
            y = ybot - g / YCAP * (ybot - ytop)
            A('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#21262d"/>' % (x0, y, x1, y))
            A('<text x="%d" y="%.1f" font-size="12" fill="%s" text-anchor="end">%d %%</text>' % (x0 - 8, y + 4, MUTED, round(g * 100)))
        for e in range(lo, hi + 1):
            x = xmap(10 ** e, lo, hi, x0, x1)
            A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#21262d"/>' % (x, ytop, x, ybot))
            A('<text x="%.1f" y="%d" font-size="12" fill="%s" text-anchor="middle">10^%d</text>' % (x, ybot + 16, MUTED, e))
        for v, name, note in thr:
            if v and 10 ** lo < v < 10 ** hi:
                x = xmap(v, lo, hi, x0, x1)
                A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#6e7681" stroke-dasharray="2 4" stroke-width="1"><title>%s: %s</title></line>'
                  % (x, ytop, x, ybot, esc(name), esc(note)))
        # 10.12.2026: несколько составляющих на одном доходе (2 595 000 000: ИПН и упрощёнка) давали две подписи
        # друг на друге; теперь одна линия на доход, составляющие перечислены в одной подписи
        po_dohodu = {}
        for (base, comp), who in sorted(clusters.items()):
            n_here = sum(1 for k, _ in who if k == tag)
            if n_here and 10 ** lo < base < 10 ** hi:
                po_dohodu.setdefault(base, []).append((comp, n_here))
        for base, comps in sorted(po_dohodu.items()):
            x = xmap(base, lo, hi, x0, x1)
            n_all = sum(n for _, n in comps)
            kratko = {"НДС к уплате": "НДС", "ИПН (упрощёнка)": "ИПН упрощ."}
            if len(comps) == 1:
                sost = comps[0][0].replace("tax:", "")
            else:   # коротко, чтобы повёрнутая подпись не заходила на точки
                sost = ", ".join("%s %d" % (kratko.get(c.replace("tax:", ""), c.replace("tax:", "")), n)
                                 for c, n in sorted(comps, key=lambda t: -t[1]))
            A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#ff7b72" stroke-dasharray="4 3" stroke-width="1.2"><title>%s</title></line>'
              % (x, ytop, x, ybot, esc("доход %s тг: %d колец, главная составляющая %s" % ("{:,}".format(base).replace(",", " "), n_all, sost))))
            A('<text x="%.1f" y="%d" font-size="11" fill="#ff7b72" transform="rotate(90 %.1f %d)">%s</text>'
              % (x + 4, ytop + 6, x + 4, ytop + 6, esc("%s тг: %d колец, %s" % ("{:,}".format(base).replace(",", " "), n_all, sost))))
        keys = Counter(keyf(r) for r in data)
        order = [k for k, _ in keys.most_common()]
        col = {k: PAL[i % len(PAL)] for i, k in enumerate(order)}
        clipped = 0
        negative = 0
        skipped = 0
        A('<g fill-opacity="0.55">')
        ring = []
        for r in data:
            inc = num(r["econ_income"])
            y = num(r["rate_direct"])
            if not inc or inc <= 0 or y is None:
                skipped += 1
                continue
            if y > YCAP:
                clipped += 1
                y = YCAP
            if y < 0:
                negative += 1   # Г4-15 п. 3: отрицательная нагрузка (возврат больше налога) ставится на нулевую линию и считается
                y = 0.0
            cx, cy = xmap(inc, lo, hi, x0, x1), ybot - y / YCAP * (ybot - ytop)
            A('<circle cx="%.1f" cy="%.1f" r="2.4" fill="%s"/>' % (cx, cy, col[keyf(r)]))
            if (tag, r["id"]) in cliffs:
                ring.append((cx, cy))
        A('</g>')
        A('<g fill="none" stroke="#ffffff" stroke-width="1.2">')
        for cx, cy in ring:
            A('<circle cx="%.1f" cy="%.1f" r="6"/>' % (cx, cy))
        A('</g>')
        lx, ly = x0, ybot + 40
        for k in order:
            wid = 40 + 7.3 * (max(len(k), 15) + 6)   # не меньше 15 знаков: английская подпись бывает длиннее русской (КФХ)
            if lx + wid > x1:
                lx, ly = x0, ly + 18
            A('<circle cx="%d" cy="%d" r="5" fill="%s"/>' % (lx + 5, ly, col[k]))
            A('<text x="%d" y="%d" font-size="12" fill="%s">%s (%d)</text>' % (lx + 14, ly + 4, MUTED, esc(k), keys[k]))
            lx += wid
        A('<text x="%d" y="%d" font-size="12" fill="%s" text-anchor="end">без дохода (не показаны): %d; выше 100 %% (на кромке): %d; ниже 0 (на нуле): %d</text>'
          % (x1, ytop - 14, MUTED, skipped, clipped, negative))
        return clipped, skipped, negative

    # 11.12.2026: коды видов субъектов и типов семей (unit_type, archetype) заменены словами
    c1, s1, n1 = panel("Хозяйствующие субъекты, цвет: режим", subj, 200, 560, lambda r: NAZV_SUBJ.get(r["unit_type"], r["unit_type"]), "subj")
    c2, s2, n2 = panel("Домохозяйства, цвет: тип семьи", hh, 700, 1060, lambda r: NAZV_HH.get(r["archetype"], r["archetype"]), "hh")
    stats.update(clip_subj=c1, clip_hh=c2, skip_subj=s1, skip_hh=s2, neg_subj=n1, neg_hh=n2, clusters={k: len(v) for k, v in clusters.items()})
    y0 = H - 120
    A('<text x="40" y="%d" font-size="13" fill="%s">Точка: один субъект или домохозяйство; x: годовой доход (тг, логарифм); y: прямая налоговая нагрузка (налоги и взносы / доход), '
      'НДС потребления не включён.</text>' % (y0, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Цвет: режим субъекта или тип семьи. Белое кольцо: +1 тг дохода даёт больше +1 тг налога (обрыв). '
      'Красный пунктир: годовой доход, на котором стоят кольца.</text>' % (y0 + 20, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Это самозанятый (300 МРП в месяц x 12), порог НДС (10 000 МРП) и предел упрощённой декларации (600 000 МРП). Серый пунктир: пороги шкал без скачка налога (месячные пересчитаны в год).</text>' % (y0 + 40, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">Читать: при одном доходе нагрузка разных режимов разная (неравенство форм), а у порогов она скачет вверх, а не растёт плавно.</text>' % (y0 + 62, FG))
    A('</svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "nagruzka_subekty.svg").write_text("\n".join(out), encoding="utf-8")
    return stats


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/nagruzka_subekty.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/nagruzka_subekty.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


def main():
    rows, cliffs, thr = load()
    print(build(rows, cliffs, thr))
    if "--png" in sys.argv:
        to_png()


if __name__ == "__main__":
    main()
