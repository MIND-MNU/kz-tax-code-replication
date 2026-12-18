"""Рисунки отчётов этапа 12 (reports/v4) из CSV в репозитории.

Запуск: python3 tools/fig_v4.py [--en]
Выход: reports/v4/fig/<имя>.png. С --en английские варианты для перевода статьи ред5 в publikaciya1/red5/en/fig
(надписи по словарю publikaciya1/red5/en/fig_terminy.csv, модуль en/fig_en.py; русский прогон от этого не меняется). Данные только из CSV, чисел не выдумываем.
Цвета: категориальный слот 1 из references/palette.md (светлая тема), без градиентов.
"""
import csv
import os
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.font_manager  # noqa: E402

# шрифт как у закоммиченных PNG (Inter); нет Inter: DejaVu Sans по умолчанию
for _d in (os.path.expanduser("~/Library/Fonts"), "/Library/Fonts"):
    for _w in ("400", "500", "600"):
        _f = os.path.join(_d, "Inter-%s.ttf" % _w)
        if os.path.exists(_f):
            matplotlib.font_manager.fontManager.addfont(_f)
plt.rcParams["font.sans-serif"] = ["Inter", "DejaVu Sans"]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# NK_FIG_V4_OUT: другая папка вывода (тесты пишут во временную, чтобы не переписывать закоммиченные PNG, К-4)
OUT = os.environ.get("NK_FIG_V4_OUT") or os.path.join(ROOT, "reports", "v4", "fig")

SERIES_1 = "#257de0"
SERIES_2 = "#f47230"
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"


def read_csv(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(TEXT2)
    ax.tick_params(colors=TEXT2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".png")
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)
    print(path)


def fig_ndsimport():
    """reports/v4/ndsimport.md: доля импорта в промежуточном потреблении по отраслям БНС 2023."""
    rows = read_csv("docs/v4/impvat/sut2023_dolya.csv")
    rows = [r for r in rows if r["импорт_промеж_к_выпуску"]]
    rows.sort(key=lambda r: float(r["импорт_промеж_к_выпуску"]), reverse=True)
    top = rows[:15]
    labels = [r["код_отрасли"] for r in top]
    vals = [float(r["импорт_промеж_к_выпуску"]) * 100 for r in top]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.bar(labels, vals, color=SERIES_1, width=0.6)
    for x, v in zip(labels, vals):
        ax.text(x, v + 0.2, f"{v:.1f}".replace(".", ","), ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_title("Импорт в промежуточном потреблении к выпуску, 15 отраслей с наибольшей долей, %",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_xlabel("Код отрасли по таблице ресурсов и использования БНС 2023", fontsize=9, color=TEXT2)
    ax.set_ylabel("%", fontsize=9, color=TEXT2)
    style(ax)
    fig.text(0.01, 0.01, "Источник: БНС, таблица ресурсов и использования за 2023 год; коды отраслей в таблице без расшифровки.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "ndsimport_dolya_importa")


def fig_zoloto():
    """reports/v4/zoloto.md: доля налогов в выручке металла по цене золота, старая и новая лицензия."""
    rows = [r for r in read_csv("docs/v4/zoloto/setka_cena.csv") if r["продукт"] == "metal"]
    series = {}
    for r in rows:
        series.setdefault(r["лицензия"], []).append((float(r["цена_usd"]), float(r["доля_выручки"]) * 100))
    fig, ax = plt.subplots(figsize=(8, 4.8))
    colors = {"old": SERIES_1, "new": SERIES_2}
    names = {"old": "старая лицензия", "new": "новая лицензия"}
    for lic in sorted(series):
        pts = sorted(series[lic])
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=colors.get(lic, TEXT2), linewidth=2,
                marker="o", markersize=4, label=names.get(lic, lic))
    ax.set_title("Налоги (налог на недра и КПН) в выручке металла, % выручки, по цене золота",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_xlabel("Цена золота, USD за унцию", fontsize=9, color=TEXT2)
    ax.set_ylabel("% выручки", fontsize=9, color=TEXT2)
    ax.legend(frameon=False, fontsize=9, loc="best")
    style(ax)
    fig.text(0.01, 0.01, "Вертикальный отрезок: порог шкалы НДПИ, два значения налога при одной цене.", fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.07, 1, 1))   # 10.12.2026: подпись в одну строку обрезалась справа
    save(fig, "zoloto_nalogi_po_cene")


def fig_medicina():
    """reports/v4/medicina.md: НДС к уплате за 2026 год, ставка 5%, все пять долей освобождённых.

    В CSV на год 25 строк: 5 долей освобождённых x 5 долей затрат. Рисуем все пять долей освобождённых,
    по одной линии на долю (от 0 до 100%), по оси X доля затрат с НДС в выручке.
    """
    rows = [r for r in read_csv("docs/v4/medicine/setka.csv") if r["год"] == "2026"]
    shares = sorted({float(r["доля_освобождённых"]) for r in rows})
    assert len(shares) == 5, shares
    blues = ["#c9dff9", "#8fbdf0", "#257de0", "#1a5fb0", "#0d3a70"]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for color, sh in zip(blues, shares):
        pts = sorted((float(r["затраты_с_НДС_доля"]), float(r["НДС_к_уплате"]) / 1e6)
                     for r in rows if float(r["доля_освобождённых"]) == sh)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, linewidth=2,
                marker="o", markersize=4, label=f"{sh * 100:.0f}%")
    xs = sorted({float(r["затраты_с_НДС_доля"]) for r in rows})
    # 10.12.2026: модель nk/applied/medicine считает клинику (выручка 100 млн тг), а не фармацевтику
    ax.set_title("Клиника с выручкой 100 млн тг, 2026: НДС к уплате при ставке 5%, млн тг",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_xlabel("Доля затрат с НДС в выручке без НДС", fontsize=9, color=TEXT2)
    ax.set_ylabel("млн тг", fontsize=9, color=TEXT2)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{x:.1f}".replace(".", ",") for x in xs])
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8, loc="upper right", title="Доля освобождённой выручки",
              title_fontsize=8)
    style(ax)
    fig.text(0.01, 0.01, "Расчёт модели по ст. 503 и 510 НК.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "medicina_nds_2026")


def fig_arenda():
    """reports/v4/arenda.md: налоги и платежи арендодателя в доле от арендной платы, доходность 4%.

    Колонка share в docs/v4/arenda/setka.csv: (всего налогов и платежей) / (арендная плата). Проверяется в коде.
    """
    rows = [r for r in read_csv("docs/v4/arenda/setka.csv") if float(r["yield"]) == 0.04]
    for r in rows:
        rent = float(r["rent"])
        total = float(r["total"])
        assert abs(float(r["share"]) - total / rent) < 1e-3, r
    forms = [("fiz", "физлицо"), ("ip_simpl", "ИП на упрощёнке"), ("ip_gen", "ИП на общем режиме"),
             ("too_simpl", "ТОО на упрощёнке"), ("too_gen", "ТОО на общем режиме")]
    values = sorted({float(r["V"]) for r in rows})
    fig, ax = plt.subplots(figsize=(8, 4.8))
    colors = [SERIES_1, "#8fbdf0", SERIES_2, "#7a7a7a", "#1a5fb0"]
    for color, (code, label) in zip(colors, forms):
        pts = sorted((float(r["V"]) / 1e6, float(r["share"]) * 100) for r in rows if r["form"] == code)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, linewidth=2, marker="o",
                markersize=4, label=label)
    ax.set_xscale("log")
    ax.set_xticks([v / 1e6 for v in values])
    ax.set_xticklabels([f"{v / 1e6:g}".replace(".", ",") for v in values])
    ax.minorticks_off()
    ax.set_title("Аренда жилья: налоги и платежи, доля в арендной плате, доходность 4%",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_xlabel("Стоимость объекта V, млн тг (логарифмическая шкала)", fontsize=9, color=TEXT2)
    ax.set_ylabel("% от арендной платы", fontsize=9, color=TEXT2)
    ax.set_ylim(bottom=0)
    # 10.12.2026: легенда слева сверху закрывала начало линии ИП на общем режиме (85% при 10 млн)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    style(ax)
    fig.text(0.01, 0.01, "Расчёт модели по нормам НК для каждой формы владения.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "arenda_nagruzka_formy")


def fig_ithub():
    """reports/v4/it_hub.md: налоги в доле от цены услуги, продажи 100 млн тг (как в тексте статьи ред5, подраздел 9.3.8;
    до 11.12.2026 рисунок строился при 300 млн), доля персонала 60%.

    Колонка доля_цены в docs/v4/ithub/setka.csv равна (всего) / (продажи за год); проверяется в коде.
    """
    rows = [r for r in read_csv("docs/v4/ithub/setka.csv")
            if r["продажи_за_год"] == "100000000" and float(r["доля_персонала"]) == 0.6]
    for r in rows:
        assert abs(float(r["доля_цены"]) - float(r["всего"]) / 100_000_000) < 1e-4, r
    forms = [("general", "общий режим"), ("simplified", "упрощённая"), ("hub", "IT-хаб")]
    services = [("maintenance", "сопровождение"), ("development", "разработка")]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    width = 0.36
    for j, (svc, svc_label) in enumerate(services):
        vals = []
        for code, _ in forms:
            hit = [float(r["доля_цены"]) * 100 for r in rows if r["услуга"] == svc and r["форма"] == code]
            assert len(hit) == 1, (svc, code)
            vals.append(hit[0])
        xs = [i + (j - 0.5) * width for i in range(len(forms))]
        color = SERIES_1 if j == 0 else SERIES_2
        ax.bar(xs, vals, width=width, color=color, label=svc_label)
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.4, f"{v:.1f}".replace(".", ","), ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_xticks(range(len(forms)))
    ax.set_xticklabels([label for _, label in forms])
    ax.set_title("IT-услуги: все налоги в доле цены, продажи 100 млн тг, доля персонала 60%",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_ylabel("% от цены услуги", fontsize=9, color=TEXT2)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9, loc="upper right")   # 10.12.2026: слева легенда закрывала подпись 34,0
    style(ax)
    fig.text(0.01, 0.01, "Расчёт модели по статьям НК для каждой формы.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "ithub_nagruzka_formy")


def fig_construction():
    """reports/v4/stroitelstvo.md: пиковый разрыв по НДС у подрядчика, без аванса, по сроку оплаты.

    Колонка пик_разрыва_НДС в docs/v4/construction/setka.csv, тенге переведены в млн тг.
    """
    rows = [r for r in read_csv("docs/v4/construction/setka.csv") if r["аванс_доля"] == "0.0"]
    months = sorted({int(r["месяцев_работ"]) for r in rows})
    colors = {6: "#8fbdf0", 12: SERIES_1, 24: "#0d3a70"}
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for m in months:
        pts = sorted((int(r["срок_оплаты_дней"]), float(r["пик_разрыва_НДС"]) / 1e6)
                     for r in rows if int(r["месяцев_работ"]) == m)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=colors[m], linewidth=2, marker="o",
                markersize=4, label=f"работы {m} мес.")
    ax.set_title("Подряд без аванса: пиковый разрыв по НДС, млн тг, по сроку оплаты",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_xlabel("Срок оплаты заказчиком, дней", fontsize=9, color=TEXT2)
    ax.set_ylabel("млн тг", fontsize=9, color=TEXT2)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    style(ax)
    fig.text(0.01, 0.01, "Расчёт модели; неоплата акта по ст. 465 НК.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "construction_pik_razriva")


def fig_carrier():
    """reports/v4/avtoperevozchik.md: НДС нетто на 1 млн тг цены перевозки, доля затрат с НДС 50%.

    Положительное значение: НДС к уплате перевозчиком; отрицательное: сумма к возврату (нулевая ставка).
    """
    rows = [r for r in read_csv("docs/v4/carrier/setka.csv") if float(r["доля_затрат_с_НДС"]) == 0.5]
    order = [("domestic", "внутри РК"), ("export_single", "экспорт, один перевозчик"),
             ("export_to_border", "экспорт до границы"), ("import_cross_border", "импорт, через границу"),
             ("import_after_border", "импорт, после границы")]
    vals = []
    for code, _ in order:
        hit = [float(r["НДС_нетто_на_1_млн"]) / 1000 for r in rows if r["рейс"] == code]
        assert len(hit) == 1, code
        vals.append(hit[0])
    fig, ax = plt.subplots(figsize=(8, 4.8))
    colors = [SERIES_2 if v > 0 else SERIES_1 for v in vals]
    ax.bar(range(len(order)), vals, color=colors, width=0.6)
    for i, v in enumerate(vals):
        ax.text(i, v + (2 if v >= 0 else -2), f"{v:g}".replace(".", ","), ha="center",
                va="bottom" if v >= 0 else "top", fontsize=8, color=TEXT)
    ax.axhline(0, color=TEXT2, linewidth=0.8)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([textwrap.fill(label, 16) for _, label in order], fontsize=8)
    ax.set_title("Перевозка: НДС нетто на 1 млн тг цены, доля затрат с НДС 50%, тыс. тг",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_ylabel("тыс. тг (+ к уплате, − к возврату)", fontsize=9, color=TEXT2)
    lim = max(abs(v) for v in vals) * 1.25
    ax.set_ylim(-lim, lim)
    style(ax)
    fig.text(0.01, 0.01, "Расчёт модели; ставка 0% на экспорт.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "avtoperevozchik_nds")


def fig_emtr():
    """reports/v4/emtr.md: предельная эффективная ставка налогообложения (EMTR) по сценариям ИП."""
    rows = read_csv("docs/v4/intl/emtr/kz_emtr_ip.csv")
    rows = [r for r in rows if r["финансирование"] == "equity" and r["EMTR_%"].strip()]
    # 10.12.2026: коды режимов (base, ip269) заменены словами; ИП здесь интеллектуальная собственность
    rezhim = {"base": "у прочих продавцов, группа IV", "ip269": "у вузов, научных организаций, стартапов (ст. 269 п. 2)"}
    labels = [f"сц. {r['сценарий']}, {rezhim.get(r['режим'], r['подпись'])}" for r in rows]
    vals = [float(r["EMTR_%"]) for r in rows]
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    labels = [labels[i] for i in order]
    vals = [vals[i] for i in order]
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(vals) + 1.8))
    fig.subplots_adjust(left=0.42, right=0.95, top=0.86, bottom=0.2)
    pos = list(range(len(vals)))
    ax.barh(pos, vals, color=SERIES_1, height=0.6)
    ax.set_yticks(pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    top = max(vals) if vals else 1
    for y, v in enumerate(vals):
        ax.text(v + top * 0.01, y, f"{v:.2f}".replace(".", ","), va="center", fontsize=8, color=TEXT)
    ax.set_xlim(0, top * 1.12)
    fig.suptitle("EMTR на покупку прав интеллектуальной собственности, финансирование собственным капиталом, %",
                 fontsize=11, color=TEXT, x=0.02, ha="left")
    ax.set_xlabel("%", fontsize=9, color=TEXT2)
    ax.tick_params(axis="y", labelsize=8, colors=TEXT2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.text(0.01, 0.02, "Методика Hanappi. Вариант ст. 269 п. 2 и ст. 337 п. 1 пп. 6) не показан: EMTR там не определена (субсидия).", fontsize=7, color=TEXT2)
    save(fig, "emtr_ip_scenarii")


def fig_marketplace():
    """reports/v4/marketplace.md: сколько остаётся продавцу из 100 тг цены, по продавцам и по цене за год."""
    # 10.12.2026: одна ставка комиссии явно (6,4%, нижняя из трёх вторичных); раньше бралась первая строка группы
    rows = [r for r in read_csv("docs/v4/marketplace/komissiya.csv")
            if r["остаётся_продавцу_на_100_тг"].strip() and float(r["доля_комиссии"]) == 0.064]
    prices = sorted({float(r["цена_за_год"]) for r in rows})
    sellers = []
    for r in rows:
        if r["продавец"] not in sellers:
            sellers.append(r["продавец"])
    fig, ax = plt.subplots(figsize=(9, 4.8))
    width = 0.8 / len(prices)
    colors = [SERIES_1, SERIES_2, "#00b894"]
    for i, price in enumerate(prices):
        vals = []
        for s in sellers:
            hit = [float(r["остаётся_продавцу_на_100_тг"]) for r in rows
                   if r["продавец"] == s and float(r["цена_за_год"]) == price]
            vals.append(hit[0] if hit else 0.0)
        xs = [j + (i - (len(prices) - 1) / 2) * width for j in range(len(sellers))]
        ax.bar(xs, vals, width=width * 0.92, color=colors[i % len(colors)],
               label=f"продажи {price / 1e6:g} млн тг в год".replace(".", ","))
    ax.set_xticks(range(len(sellers)))
    nazv = {"self_employed": "самозанятый", "ip_simpl": "ИП, упрощённая", "ip_gen": "ИП, общий режим",
            "too_gen": "ТОО, общий режим", "too_simpl": "ТОО, упрощённая",
            # 11.12.2026: два варианта базы НДС иностранной компании (Н4.6-2) словами вместо foreign_A/foreign_B
            "foreign_A": "иностр. компания, вариант А", "foreign_B": "иностр. компания, вариант Б"}
    ax.set_xticklabels([nazv.get(x, x) for x in sellers], rotation=20, ha="right", fontsize=8)
    ax.set_ylabel("тг из 100 тг цены", fontsize=9, color=TEXT2)
    ax.set_title("Маркетплейс: сколько остаётся продавцу из 100 тг цены после комиссии 6,4% и налогов",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
    style(ax)
    fig.text(0.01, 0.01, "Ставки комиссии по вторичным источникам, без НДС.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "marketplace_ostaetsya_prodavcu")


def fig_pererabotchik():
    """reports/v4/pererabotchik.md: замороженный остаток НДС по источнику сырья и каналу продажи."""
    rows = read_csv("docs/v4/pererabotchik/shemy.csv")
    rows = [r for r in rows if r["замороженный_остаток_тг"].strip()]
    rows.sort(key=lambda r: float(r["замороженный_остаток_тг"]))
    # 11.12.2026: коды источника сырья (third, eaeu) заменены словами
    ist = {"third": "третьи страны", "eaeu": "ЕАЭС"}
    labels = [f"{ist.get(r['источник'], r['источник'])}, {r['продажа']}, {r['порядок возврата']}" for r in rows]
    vals = [float(r["замороженный_остаток_тг"]) / 1e6 for r in rows]
    pos = list(range(len(vals)))
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(vals) + 1.8))
    fig.subplots_adjust(left=0.5, right=0.95, top=0.88, bottom=0.14)
    ax.barh(pos, vals, color=SERIES_1, height=0.6)
    ax.set_yticks(pos)
    ax.set_yticklabels(labels, fontsize=7.5)
    top = max(vals) if vals else 1
    for y, v in enumerate(vals):
        ax.text(v + top * 0.01, y, f"{v:.1f}".replace(".", ","), va="center", fontsize=7.5, color=TEXT)
    ax.set_xlim(0, top * 1.12)
    ax.set_xlabel("млн тг замороженного НДС (остаток)", fontsize=9, color=TEXT2)
    fig.suptitle("Переработчик: замороженный остаток НДС по схемам, млн тг",
                 fontsize=11, color=TEXT, x=0.02, ha="left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.text(0.01, 0.02, "Расчёт модели при годовом ввозном НДС 192 млн тг.",
             fontsize=7, color=TEXT2)
    save(fig, "pererabotchik_zamorozhennyi_ostatok")


def fig_zerno_sroki():
    """reports/v4/zerno.md: срок возврата НДС по периодам, дней от конца квартала."""
    rows = read_csv("docs/v4/zerno/vozvrat_sroki_po_godam.csv")
    col = "дней от конца квартала (подача в последний день)"
    rows = [r for r in rows if r[col].strip()]
    labels = [textwrap.fill(f"{r['период']}: {r['правило']}", 58) for r in rows]
    vals = [float(r[col]) for r in rows]
    pos = list(range(len(vals)))
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(vals) + 1.8))
    fig.subplots_adjust(left=0.42, right=0.95, top=0.88, bottom=0.14)
    ax.barh(pos, vals, color=SERIES_1, height=0.6)
    ax.set_yticks(pos)
    ax.set_yticklabels(labels, fontsize=7)
    ax.invert_yaxis()
    top = max(vals) if vals else 1
    for y, v in enumerate(vals):
        ax.text(v + top * 0.01, y, f"{v:g}".replace(".", ","), va="center", fontsize=7.5, color=TEXT)
    ax.set_xlim(0, top * 1.12)
    ax.set_xlabel("дней от конца квартала (подача в последний день)", fontsize=9, color=TEXT2)
    fig.suptitle("Зерно: срок возврата НДС по периодам и правилам, дней",
                 fontsize=11, color=TEXT, x=0.02, ha="left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.text(0.01, 0.02, "Сроки по НК в редакциях соответствующих лет.",
             fontsize=7, color=TEXT2)
    save(fig, "zerno_sroki_vozvrata")


def fig_selhoz():
    """reports/v4/selhoz.md: доля налогов и платежей в выручке зерна по формам и размеру выручки, без НДС.

    Колонка доля_выручки в docs/v4/selhoz/setka_cena_s_nds.csv (поле share ядра nk/applied/selhoz). Точки там,
    где строка есть в CSV; пропуски не заполняются.
    """
    rows = [r for r in read_csv("docs/v4/selhoz/setka_cena_s_nds.csv")
            if r["продукция"] == "зерно (тонна)" and r["НДС_учёт"] == "False"]
    forms = [("kfh_spec", "КФХ, спецрежим"), ("kfh_oyr", "КФХ, общий порядок"),
             ("too_oyr", "ТОО, общий порядок (совпадает с кооперативом)"),
             ("too_simpl", "ТОО, упрощённая декларация"), ("coop", "сельхозкооператив")]
    colors = [SERIES_1, "#8fbdf0", SERIES_2, "#1a5fb0", "#7a7a7a"]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for color, (code, label) in zip(colors, forms):
        pts = sorted((float(r["выручка"]) / 1e6, float(r["доля_выручки"]) * 100)
                     for r in rows if r["форма"] == code)
        if not pts:
            continue
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, linewidth=2, marker="o",
                markersize=4, label=label)
    ax.set_xscale("log")
    revs = sorted({float(r["выручка"]) / 1e6 for r in rows})
    ax.set_xticks(revs)
    ax.set_xticklabels([f"{v:g}".replace(".", ",") for v in revs])
    ax.minorticks_off()
    # 10.12.2026: на рисунке только хозяйства не на учёте по НДС (НДС_учёт = False), продажа конечному покупателю;
    # обрывы линий подписаны их причинами, иначе заголовок «без НДС» вводил в заблуждение
    ax.set_title("Зерно, продажа конечному покупателю: налоги и платежи в % выручки\n"
                 "(только хозяйства, не состоящие на учёте по НДС)",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_xlabel("Выручка, млн тг (логарифмическая шкала)", fontsize=9, color=TEXT2)
    ax.set_ylabel("% выручки (с невозмещаемым входным НДС)", fontsize=9, color=TEXT2)
    ax.annotate("общий порядок и кооператив: с выручки 37,3 млн\n(оборот с НДС 43,25 млн тг, порог) учёт по НДС\nобязателен, дальше линий нет",
                xy=(20, 13.17), xytext=(6.2, 3.2), fontsize=7.5, color=TEXT2,
                arrowprops=dict(arrowstyle="-", color=TEXT2, linewidth=0.7))
    ax.annotate("спецрежим КФХ: при 1 000 млн тг площадь выше\nпредела 3 500 га (ст. 728 п. 2 пп. 2)), точки нет",
                xy=(300, 8.54), xytext=(80, 3.2), fontsize=7.5, color=TEXT2,
                arrowprops=dict(arrowstyle="-", color=TEXT2, linewidth=0.7))
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    style(ax)
    fig.text(0.01, 0.01, "Расчёт модели по нормам НК для каждой формы хозяйствования.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "selhoz_zerno_formy")


def fig_zagranica():
    """reports/v4/zerno_zagranica.md: чистая приведённая стоимость по узлам, три варианта, млн долл. США.

    Поля NPV_аренда, NPV_покупка, NPV_строительство в docs/v4/zerno/zagranica_uzly.csv (в долларах, как в отчёте).
    """
    rows = read_csv("docs/v4/zerno/zagranica_uzly.csv")
    variants = [("NPV_аренда", "аренда", "#8fbdf0"), ("NPV_покупка", "покупка", SERIES_1),
                ("NPV_строительство", "строительство", SERIES_2)]
    nodes = [r["узел"].split(",")[0].split(" (")[0] for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    width = 0.26
    for j, (key, label, color) in enumerate(variants):
        vals = [float(r[key]) / 1e6 for r in rows]
        xs = [i + (j - 1) * width for i in range(len(rows))]
        ax.bar(xs, vals, width=width, color=color, label=label)
        for x, v in zip(xs, vals):
            ax.text(x, v + (0.4 if v >= 0 else -0.4), f"{v:.1f}".replace(".", ","), ha="center",
                    va="bottom" if v >= 0 else "top", fontsize=7, color=TEXT)
    ax.axhline(0, color=TEXT2, linewidth=0.8)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([textwrap.fill(n, 18) for n in nodes], fontsize=8)
    ax.set_title("Зерно за рубежом: NPV по узлам и вариантам, млн долл. США",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_ylabel("млн долл. США", fontsize=9, color=TEXT2)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    style(ax)
    fig.text(0.01, 0.01, "Расчёт модели; затраты и ставка дисконта по допущениям.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "zerno_zagranica_npv")


def fig_vozvrat_otrasli():
    """reports/v4/vozvrat_otrasli.md: цена отвлечённых денег на 1 млрд тг НДС в год, по строкам отраслей.

    Поле цена_денег_тг_в_год в docs/v4/impvat/otrasli.csv (млн тг в год на 1 млрд тг НДС к возврату).
    Строки без задержки (дни = 0) не рисуем.
    """
    rows = [r for r in read_csv("docs/v4/impvat/otrasli.csv") if float(r["дни"] or 0) > 0]
    rows.sort(key=lambda r: float(r["цена_денег_тг_в_год"]))
    labels = [textwrap.fill(r["отрасль"], 52) for r in rows]
    vals = [float(r["цена_денег_тг_в_год"]) / 1e6 for r in rows]
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(rows) + 1.6))
    ax.barh(range(len(rows)), vals, color=SERIES_1, height=0.6)
    for i, v in enumerate(vals):
        ax.text(v + 0.8, i, f"{v:.1f}".replace(".", ","), va="center", fontsize=7.5, color=TEXT)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(labels, fontsize=6.5)
    ax.set_xlim(0, max(vals) * 1.15)
    ax.set_title("Возврат НДС: цена задержки на 1 млрд тг НДС, млн тг в год",
                 fontsize=11, color=TEXT, loc="left")
    ax.set_xlabel("млн тг в год на 1 млрд тг НДС (у нового завода разовая цена)", fontsize=9, color=TEXT2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.text(0.01, 0.01, "Сроки возврата и цена денег по допущениям модели.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save(fig, "vozvrat_otrasli_cena_deneg")


def fig_fari():
    """reports/v4/fari.md: доля государства (AETR, %) по цене, три продукта, по режимам налогообложения.

    Поля продукт, режим, цена, AETR в docs/v4/intl/fari/aetr_po_cene.csv. Пустое AETR (база NPV < 0) не рисуем.
    """
    rows = read_csv("docs/v4/intl/fari/aetr_po_cene.csv")
    products = [("gold", "золото, долл./унция"), ("copper", "медь, долл./т"), ("oil", "нефть, долл./барр.")]
    styles = {"ndpi": (SERIES_1, "НДПИ"), "royalty": (SERIES_2, "роялти")}
    fig, axes = plt.subplots(1, 3, figsize=(9, 4.2), sharey=True)
    for ax, (code, title) in zip(axes, products):
        for mode, (color, label) in styles.items():
            pts = sorted((float(r["цена"]), float(r["AETR, %"]))
                         for r in rows if r["продукт"] == code and r["режим"] == mode and r["AETR, %"])
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, linewidth=2,
                        marker="o", markersize=4, label=label)
        ax.set_title(title, fontsize=9, color=TEXT, loc="left")
        ax.set_xlabel("цена", fontsize=8, color=TEXT2)
        style(ax)
    axes[0].set_ylabel("AETR, % (доля государства)", fontsize=9, color=TEXT2)
    axes[0].set_ylim(bottom=0)
    axes[0].legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle("Доля государства (AETR) по цене: золото, медь, нефть", fontsize=11, color=TEXT,
                 x=0.01, ha="left")
    fig.text(0.01, 0.01, "Расчёт модели по методике МВФ FARI.",
             fontsize=7, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    save(fig, "fari_aetr_po_cene")


def main(lang="ru"):
    global OUT
    if lang == "en":
        sys.path.insert(0, os.path.join(ROOT, "publikaciya1", "red5", "en"))
        import fig_en
        OUT = os.environ.get("NK_FIG_V4_OUT") or os.path.join(ROOT, "publikaciya1", "red5", "en", "fig")
        with fig_en.anglijskij():
            _vse()
        fig_en.prover()
    else:
        _vse()


def _vse():
    fig_ndsimport()
    fig_zoloto()
    fig_medicina()
    fig_emtr()
    fig_marketplace()
    fig_pererabotchik()
    fig_zerno_sroki()
    fig_arenda()
    fig_ithub()
    fig_construction()
    fig_carrier()
    fig_selhoz()
    fig_zagranica()
    fig_vozvrat_otrasli()
    fig_fari()


if __name__ == "__main__":
    sys.exit(main("en" if "--en" in sys.argv[1:] else "ru"))
