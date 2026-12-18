"""Административная нагрузка по видам субъектов (PLAN4.md, 12.V7): reports/v4/viz/admin_nagruzka.svg (+ PNG).

Источники: data/results/v3_chasy_form.csv (часы в год и отношение затрат к налогу, сценарии S0, S1, S2:
reports/v3/chasy_form.md), data/results/v3_admin.csv (число форм и платежей в год, пункт 11.42).
Три панели, строка: вид субъекта (число в выборке 1 800).
A: медиана часов в год на сдачу форм и платежи (S0 часы первого прохода; S1 1 ч + 2 мин на показатель формы;
   S2 = S0 x 2 с бухсопровождением).
B: медиана числа форм и платежей в год (по первой волне и по обеим волнам кодекса).
C: доля субъектов, у которых затраты на администрирование выше 10 % налога (среди субъектов с налогом больше 0);
   полная полоса: верхняя оценка (час в 3 раза дороже МЗП/168), метка: нижняя оценка.
Числа считаются из файлов. Запуск: python3 tools/make_viz_admin.py [--png]
"""
import csv
import html
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "v4" / "viz"
BG, FG, MUTED = "#0d1117", "#c9d1d9", "#8b949e"
SC = {"S0": "#58a6ff", "S1": "#3fb950", "S2": "#d29922"}
LIM = 0.10


def esc(s):
    return html.escape(str(s), quote=True)


def f(v):
    return float(v) if v not in ("", None) else None


def load():
    with open(ROOT / "data/results/v3_chasy_form.csv", encoding="utf-8", newline="") as fh:
        ch = list(csv.DictReader(fh))
    with open(ROOT / "data/results/v3_admin.csv", encoding="utf-8", newline="") as fh:
        ad = list(csv.DictReader(fh))
    hours = defaultdict(lambda: defaultdict(list))
    ratio = defaultdict(lambda: defaultdict(list))
    cnt = defaultdict(set)
    for r in ch:
        hours[r["type"]][r["scenario"]].append(f(r["hours"]))
        cnt[r["type"]].add(r["subject_id"])
        x = f(r["ratio_low"])
        if x is not None:
            ratio[r["type"]][r["scenario"]].append(x)
    forms = defaultdict(lambda: ([], [], [], []))
    for r in ad:
        t = forms[r["type"]]
        t[0].append(f(r["forms_per_year"]))
        t[1].append(f(r["forms_both_waves"]))
        t[2].append(f(r["payments_per_year"]))
        t[3].append(f(r["payments_both_waves"]))
    types = sorted(hours, key=lambda t: -statistics.median(hours[t]["S0"]))
    stats = {}
    for t in types:
        stats[t] = dict(
            n=len(cnt[t]),
            hours={s: statistics.median(hours[t][s]) for s in SC},
            forms=(statistics.median(forms[t][0]), statistics.median(forms[t][1])),
            pays=(statistics.median(forms[t][2]), statistics.median(forms[t][3])),
            share_low={s: sum(1 for v in ratio[t][s] if v > LIM) / len(ratio[t][s]) if ratio[t][s] else None for s in SC},
            share_high={s: sum(1 for v in ratio[t][s] if 3 * v > LIM) / len(ratio[t][s]) if ratio[t][s] else None for s in SC},
        )
    return types, stats


# 10.12.2026: подписи строк по-русски (в статье коды too_general_large и т. п. не читаются)
NAZV = {"too_general_large": "ТОО общ., крупное", "too_general_medium": "ТОО общ., среднее",
        "too_general_small": "ТОО общ., малое", "too_simplified": "ТОО, упрощённая", "ip_general": "ИП, общий режим",
        "ip_simplified": "ИП, упрощённая", "farm": "КФХ", "self_employed": "самозанятый"}


def pct(v):
    return ("%.1f" % (v * 100)).replace(".", ",") + " %"


def vyvod(types, stats):
    """Строка «Читать» из тех же чисел, что панели A и C (10.12.2026: прежний текст был записан руками по старым
    данным и противоречил панели C)."""
    hmax = max(types, key=lambda t: stats[t]["hours"]["S2"])
    hi = sorted((t for t in types if stats[t]["share_high"]["S2"]), key=lambda t: -stats[t]["share_high"]["S2"])
    lo = [t for t in types if any(stats[t]["share_low"][s] for s in SC)]
    txt = "Читать: больше всего часов: %s, %.0f ч при S2. Затраты выше 10 %% налога при верхней оценке часа (S2) чаще всего: " % (
        NAZV.get(hmax, hmax), stats[hmax]["hours"]["S2"])
    txt += ", ".join("%s %s" % (NAZV.get(t, t), pct(stats[t]["share_high"]["S2"])) for t in hi[:3])
    if lo:
        txt += "; при нижней оценке не ноль только: " + ", ".join(
            "%s до %s" % (NAZV.get(t, t), pct(max(stats[t]["share_low"].values()))) for t in lo)
    else:
        txt += "; при нижней оценке у всех видов 0"
    return txt + "."


def build(types, stats):
    W, rowh = 1800, 64
    top = 230
    H = top + rowh * len(types) + 150
    out = []
    A = out.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="40" y="46" font-size="26" fill="%s" font-weight="bold">Административная нагрузка по видам субъектов: часы, формы, платежи</text>' % FG)
    n = sum(s["n"] for s in stats.values())
    mxh = max(max(s["hours"].values()) for s in stats.values())
    cnt = [("субъектов", n), ("видов", len(types)), ("макс. медиана часов в год (S2)", round(mxh)),
           ("сценария часов", len(SC))]
    cw = (W - 80) / len(cnt)
    for k, (lab, val) in enumerate(cnt):
        A('<text x="%.0f" y="104" font-size="32" fill="%s" font-weight="bold">%s</text>' % (40 + k * cw, FG, esc("{:,}".format(val).replace(",", " "))))
        A('<text x="%.0f" y="128" font-size="14" fill="%s">%s</text>' % (40 + k * cw, MUTED, esc(lab)))
    xs = [40, 640, 1240]
    pw = 540
    labw = 0
    heads = ["A. Часы в год (медиана), S0 / S1 / S2", "B. Форм и платежей в год (медиана)",
             "C. Затраты выше 10 % налога: доля, верхняя / нижняя"]
    for k, h in enumerate(heads):
        A('<text x="%d" y="%d" font-size="15" fill="%s" font-weight="bold">%s</text>' % (xs[k], top - 36, FG, esc(h)))
    # легенда сценариев
    lx = 40
    for s, c in SC.items():
        A('<rect x="%d" y="156" width="14" height="14" fill="%s"/>' % (lx, c))
        A('<text x="%d" y="168" font-size="13" fill="%s">%s</text>' % (lx + 20, MUTED, {"S0": "S0: часы первого прохода", "S1": "S1: 1 ч + 2 мин на показатель", "S2": "S2: S0 x 2, бухсопровождение"}[s]))
        lx += 290
    A('<rect x="%d" y="156" width="14" height="14" fill="#a371f7"/><text x="%d" y="168" font-size="13" fill="%s">форм (светлее: обе волны)</text>' % (lx, lx + 20, MUTED))
    A('<rect x="%d" y="156" width="14" height="14" fill="#f778ba"/><text x="%d" y="168" font-size="13" fill="%s">платежей (светлее: обе волны)</text>' % (lx + 250, lx + 270, MUTED))
    mxf = max(max(s["forms"][1], s["pays"][1]) for s in stats.values())
    for r, t in enumerate(types):
        y = top + r * rowh
        st = stats[t]
        if r % 2 == 0:
            A('<rect x="30" y="%d" width="%d" height="%d" fill="#161b22"/>' % (y - 8, W - 60, rowh))
        A('<text x="40" y="%d" font-size="14" fill="%s" font-weight="bold">%s</text>' % (y + 14, FG, esc(NAZV.get(t, t))))
        A('<text x="40" y="%d" font-size="12" fill="%s">n = %d</text>' % (y + 32, MUTED, st["n"]))
        # панель A
        bx = xs[0] + 185
        for j, s in enumerate(SC):
            v = st["hours"][s]
            w = v / mxh * (pw - 240)
            A('<rect x="%d" y="%d" width="%.1f" height="12" fill="%s"/>' % (bx, y + j * 16 - 4, w, SC[s]))
            A('<text x="%.1f" y="%d" font-size="11" fill="%s">%s</text>' % (bx + w + 4, y + j * 16 + 6, MUTED, ("%.1f" % v).replace(".", ",")))
        # панель B
        bx = xs[1] + 10
        mf = pw - 120
        for j, (lab, vals, col, col2) in enumerate((("ф", st["forms"], "#a371f7", "#d2b8ff"), ("п", st["pays"], "#f778ba", "#ffb3d9"))):
            wb = vals[1] / mxf * mf
            wa = vals[0] / mxf * mf
            A('<rect x="%d" y="%d" width="%.1f" height="12" fill="%s"/>' % (bx, y + j * 22 - 2, wb, col2))
            A('<rect x="%d" y="%d" width="%.1f" height="12" fill="%s"/>' % (bx, y + j * 22 - 2, wa, col))
            A('<text x="%.1f" y="%d" font-size="11" fill="%s">%s %.0f (обе волны %.0f)</text>' % (bx + wb + 4, y + j * 22 + 8, MUTED, lab, vals[0], vals[1]))
        # панель C
        bx = xs[2] + 10
        for j, s in enumerate(SC):
            hi, lo = st["share_high"][s], st["share_low"][s]
            if hi is None:
                continue
            w = hi * (pw - 150)
            A('<rect x="%d" y="%d" width="%.1f" height="12" fill="%s" fill-opacity="0.9"/>' % (bx, y + j * 16 - 4, w, SC[s]))
            xl = bx + lo * (pw - 150)
            A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#ffffff" stroke-width="2"/>' % (xl, y + j * 16 - 6, xl, y + j * 16 + 10))
            A('<text x="%.1f" y="%d" font-size="11" fill="%s">%s / %s</text>' % (bx + w + 4, y + j * 16 + 6, MUTED, pct(hi), pct(lo)))
    y0 = H - 112
    A('<text x="40" y="%d" font-size="13" fill="%s">Строка: вид субъекта синтетической популяции (первая волна кодекса: ИПН, КПН, НДС, соцплатежи, спецрежимы; ККМ и ЭСФ в расчёт не входят). '
      'Часы: формы по приказу МФ № 695, платёж 0,25 ч.</text>' % (y0, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">C: стоимость часа МЗП/168 = 506 тг (нижняя оценка, белая метка) и в 3 раза выше (верхняя оценка, полоса); '
      'в доле участвуют субъекты с налогом больше 0 (знаменатель определён).</text>' % (y0 + 20, MUTED))
    A('<text x="40" y="%d" font-size="13" fill="%s">%s</text>' % (y0 + 40, FG, esc(vyvod(types, stats))))
    A('</svg>')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "admin_nagruzka.svg").write_text("\n".join(out), encoding="utf-8")
    return dict(types=len(types), n=n, maxh=mxh)


def to_png():
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const fs=require('fs');"
        "const p=process.argv[1]+'/admin_nagruzka.svg';const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/admin_nagruzka.png'});await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


def main():
    types, stats = load()
    print(build(types, stats))
    if "--png" in sys.argv:
        to_png()


if __name__ == "__main__":
    main()
