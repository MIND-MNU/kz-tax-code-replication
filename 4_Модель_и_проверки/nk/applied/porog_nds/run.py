"""12.14: таблицы docs/v4/porog_nds/*.csv и рисунок publikaciya1/red5/fig/porog_nds_pribyl.png
(--en: только английский рисунок publikaciya1/red5/en/fig/porog_nds_pribyl.png).
Запуск из корня репозитория: PYTHONHASHSEED=0 python -m nk.applied.porog_nds.run"""
import csv
import os

import pandas as pd

from nk.applied.porog_nds.model import (KPN, MRP, SIMPL, Subekt, koef_k, lovushka, marzha_vybora_uproshchenki, mertvaya_zona, obryv,
                                        ostatki, platelshchik, porog, stavka, tochka_bezubytochnosti_sc)

OUT = 'docs/v4/porog_nds'
FIG = 'publikaciya1/red5/fig/porog_nds_pribyl.png'
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
FIG_EN = os.path.join(ROOT, 'publikaciya1', 'red5', 'en', 'fig', 'porog_nds_pribyl.png')
OUR = ('ip_general', 'too_general_small', 'too_general_medium', 'too_general_large')     # общий режим: могут стать плательщиками (ст. 99 п. 3)
SNR = ('ip_simplified', 'too_simplified', 'self_employed', 'farm')                        # специальные режимы: на учёт не встают (ст. 99 п. 3 пп. 4))
B_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)
SC_GRID = (0.0, 0.2, 0.4, 0.6, 0.8)
M_GRID = (0.05, 0.10, 0.15, 0.20)


def _w(name, rows):
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def normy():
    t17, t25 = porog('2017'), porog('2025')
    return [
        {'параметр': 'порог обязательной постановки, МРП', 'НК 2017': 20000, 'НК 2025': 10000,
         'норма 2017': 'ст. 82 п. 4 ч. 1', 'норма 2025': 'ст. 99 п. 4 пп. 2), ст. 101 п. 1'},
        {'параметр': 'порог при МРП 2026 года (4 325 тг), тг', 'НК 2017': round(t17), 'НК 2025': round(t25),
         'норма 2017': 'ст. 82 п. 4 ч. 1', 'норма 2025': 'ст. 99 п. 4 пп. 2)'},
        {'параметр': 'ставка, %', 'НК 2017': round(stavka('2017') * 100), 'НК 2025': round(stavka('2025') * 100),
         'норма 2017': 'ст. 422 п. 1', 'норма 2025': 'ст. 503 п. 1'},
        {'параметр': 'НДС в цене с налогом (ставка / (100% + ставка)), %', 'НК 2017': round(stavka('2017') / (1 + stavka('2017')) * 100, 2),
         'НК 2025': round(stavka('2025') / (1 + stavka('2025')) * 100, 2), 'норма 2017': 'ст. 422 п. 1', 'норма 2025': 'ст. 503 п. 1'},
        {'параметр': 'срок заявления', 'НК 2017': 'не позднее 10 рабочих дней со дня окончания месяца превышения',
         'НК 2025': 'не позднее 5 рабочих дней со дня превышения; при сделке сверх порога до оборота по ней',
         'норма 2017': 'ст. 82 п. 2 ч. 2', 'норма 2025': 'ст. 101 п. 3, 4'},
        {'параметр': 'снятие при обороте ниже порога', 'НК 2017': 'по заявлению плательщика', 'НК 2025': 'не предусмотрено',
         'норма 2017': 'ст. 85 п. 1', 'норма 2025': 'ст. 103 п. 1 (два основания: переход на спецрежим, прекращение деятельности)'},
        {'параметр': 'плательщик на специальном режиме', 'НК 2017': 'может быть плательщиком; обороты ИП на упрощённой декларации по безналичным расчётам в пределах 124 184 МРП в минимум не включаются',
         'НК 2025': 'постановке не подлежит, плательщиком не является', 'норма 2017': 'ст. 82 п. 1, п. 4 ч. 2',
         'норма 2025': 'ст. 99 п. 3 пп. 4), ст. 722 п. 4 пп. 2)'},
        {'параметр': 'зачёт НДС по остаткам товаров при постановке', 'НК 2017': 'есть', 'НК 2025': 'есть (налоговый регистр, подтверждение счётом-фактурой)',
         'норма 2017': 'ст. 400 п. 1 пп. 4)', 'норма 2025': 'ст. 480 п. 7 пп. 3), ст. 481 п. 4'},
        {'параметр': 'ставка по остаткам запасов при снятии', 'НК 2017': 'на дату снятия', 'НК 2025': 'на дату снятия',
         'норма 2017': 'ст. 422 п. 3', 'норма 2025': 'ст. 503 п. 5 пп. 1)'},
    ]


def setka():
    rows = []
    for kod in ('2017', '2025'):
        for b in B_GRID:
            for sc in SC_GRID:
                o = obryv(Subekt(0, b, sc, 1.0), kod)
                rows.append({'кодекс': kod, 'b_доля_B2B': b, 'sc_закупки_с_зачётом': sc, 'порог_тг': round(o['porog']),
                             'скачок_до_КПН_тг': round(o['skachok_do_kpn']), 'скачок_после_КПН_тг': round(o['skachok_posle_kpn']),
                             'скачок_доля_выручки_%': round(o['dolya_vyruchki'] * 100, 2) + 0.0,
                             'безубыточность_sc': round(tochka_bezubytochnosti_sc(b), 2)})
    return rows


def setka_buyer():
    rows = []
    for sc in SC_GRID:
        o = obryv(Subekt(0, 0.0, sc, 1.0), '2025', 'buyer')
        rows.append({'кодекс': '2025', 'b_доля_B2B': 0.0, 'sc_закупки_с_зачётом': sc, 'НДС_несёт': 'покупатель',
                     'скачок_до_КПН_тг': round(o['skachok_do_kpn']), 'скачок_доля_выручки_%': round(o['dolya_vyruchki'] * 100, 2) + 0.0})
    return rows


def mertvye_zony():
    rows = []
    for b, sc in ((0.0, 0.0), (0.0, 0.4), (0.0, 0.6), (0.5, 0.2), (0.5, 0.4)):
        for m in M_GRID:
            r = {'b_доля_B2B': b, 'sc_закупки_с_зачётом': sc, 'маржа_m': m}
            for kod in ('2017', '2025'):
                z = mertvaya_zona(m, b, sc, kod)
                r[f'k_{kod}_%'] = round(koef_k(b, sc, kod) * 100, 2)
                r[f'R2_{kod}_тг'] = '' if z is None else round(z)
                r[f'R2_к_порогу_{kod}'] = 'не догоняет' if z is None else round(z / porog(kod), 2)
            rows.append(r)
    return rows


def rezhim():
    rows = []
    for b in B_GRID:
        for sc in SC_GRID:
            rows.append({'b_доля_B2B': b, 'sc_закупки_с_зачётом': sc, 'k_%': round(koef_k(b, sc) * 100, 2),
                         'маржа_выше_которой_упрощёнка_выгоднее_%': round(marzha_vybora_uproshchenki(b, sc) * 100, 1)})
    return rows


def populyaciya():
    d = pd.read_csv('data/results/subjects_vat.csv')
    t17, t25 = porog('2017'), porog('2025')
    rows = []
    for name, sel in (('общий режим', d.type.isin(OUR)), ('специальные режимы', d.type.isin(SNR)), ('все', d.type.notna())):
        x = d[sel]
        rows.append({'группа': name, 'всего': len(x),
                     'выше_порога_2017': int((x.turnover > t17).sum()),
                     'выше_порога_2025': int((x.turnover > t25).sum()),
                     'между_порогами_(2025,2017]': int(((x.turnover > t25) & (x.turnover <= t17)).sum()),
                     'в_окрестности_±20%_порога_2025': int(((x.turnover >= 0.8 * t25) & (x.turnover <= 1.2 * t25)).sum()),
                     'на_учёте_по_НДС': int(x.vat_registered.sum())})
    return rows


def populyaciya_subekty():
    """Субъекты общего режима с оборотом от 0,8 до 2 порогов 2025: скачок нагрузки при постановке по их закупкам и экспорту, в диапазоне
    допущений о доле B2B (0 и 0,5) и доле закупок у плательщиков (1 и 0,5) (dopushcheniya.csv, 14-3)."""
    d = pd.read_csv('data/results/subjects_vat.csv')
    t25 = porog('2025')
    x = d[d.type.isin(OUR) & (d.turnover >= 0.8 * t25) & (d.turnover <= 2 * t25)].sort_values('turnover')
    rows = []
    for _, r in x.iterrows():
        c = min(r.purchases / r.turnover, 1.0)
        e = min(r.export_turnover / r.turnover, 1.0)
        row = {'subject_id': int(r.subject_id), 'тип': r.type, 'оборот_тг': round(r.turnover), 'закупки_к_обороту': round(c, 3),
               'экспорт_к_обороту': round(e, 3), 'прибыль_к_обороту': round(r.profit_before_tax / r.turnover, 3)}
        for b, s in ((0.0, 1.0), (0.0, 0.5), (0.5, 1.0)):
            be = min(b, 1 - e)
            p = platelshchik(Subekt(r.turnover, be, c, s, e))
            row[f'скачок_b{b}_s{s}_тг'] = round(p['nagruzka'])
            row[f'скачок_b{b}_s{s}_%'] = round(p['nagruzka'] / r.turnover * 100, 2)
        rows.append(row)
    return rows


def svodka_populyacii(sub):
    df = pd.DataFrame(sub)
    rows = []
    for col in ('b0.0_s1.0', 'b0.0_s0.5', 'b0.5_s1.0'):
        v = df[f'скачок_{col}_тг']
        rows.append({'вариант': col, 'субъектов': len(df), 'скачок_больше_0': int((v > 0).sum()),
                     'медиана_тг': round(v.median()), 'медиана_%_оборота': round(df[f'скачок_{col}_%'].median(), 2),
                     'максимум_тг': round(v.max())})
    return rows


def primery():
    lv = lovushka(45_000_000, 40_000_000, 0.0, 0.6)
    os_ = ostatki(20_000_000, 20_000_000)
    a = ostatki(20_000_000, 0, variant_snr='A')
    b = ostatki(20_000_000, 0, variant_snr='B')
    return [
        {'пример': 'Н4.14-2: ТОО, розница населению, закупки 60% у плательщиков, оборот 2026 45 000 000, затем 40 000 000 в год',
         'показатель': 'НДС к уплате в год на учёте', 'значение_тг': round(lv['nds_k_uplate_v_god'])},
        {'пример': 'Н4.14-2', 'показатель': 'то же у конкурента с оборотом 40 000 000 без учёта', 'значение_тг': 0},
        {'пример': 'Н4.14-2', 'показатель': 'нагрузка за 4 года (2027-2030)', 'значение_тг': round(lv['nagruzka_za_let'])},
        {'пример': 'Н4.14-3: снятие с учёта в 2026, запасы 20 000 000 по балансу, куплены в 2025', 'показатель': 'зачёт при покупке (12%)',
         'значение_тг': round(os_['zachet_zapasy'])},
        {'пример': 'Н4.14-3', 'показатель': 'НДС по остаткам запасов при снятии (16%)', 'значение_тг': round(os_['nds_zapasy'])},
        {'пример': 'Н4.14-3', 'показатель': 'сверх взятого зачёта', 'значение_тг': round(os_['sverh_zacheta_zapasy'])},
        {'пример': 'Н4.14-3: основные средства 20 000 000, куплены в 2025', 'показатель': 'НДС при снятии (ставка на дату приобретения 12%)',
         'значение_тг': round(os_['nds_os'])},
        {'пример': 'Н4.14-3: плательщик НДС на спецрежиме по НК 2017, запасы 20 000 000', 'показатель': 'НДС по остаткам, вариант А Р4.14-1',
         'значение_тг': round(a['nds_zapasy'])},
        {'пример': 'Н4.14-3', 'показатель': 'НДС по остаткам, вариант Б Р4.14-1', 'значение_тг': round(b['nds_zapasy'])},
    ]


def risunok(path=None, lang='ru'):
    """Рисунок в path (по умолчанию FIG, для lang='en' FIG_EN; надписи по словарю publikaciya1/red5/en/fig_terminy.csv)."""
    if lang == 'en':
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'publikaciya1', 'red5', 'en'))
        import fig_en
        with fig_en.anglijskij('porog_nds_pribyl'):
            _risunok(path or FIG_EN)
        fig_en.prover()
        return
    _risunok(path or FIG)


def _risunok(path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams['font.family'] = 'DejaVu Sans'
    m, b, sc = 0.10, 0.0, 0.6
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150)
    fig.patch.set_facecolor('white')
    xs = [i * 0.5e6 for i in range(1, 401)]
    for kod, col, lab in (('2017', '#7f7f7f', 'НК 2017: порог 20 000 МРП, ставка 12%'), ('2025', '#1f4e9c', 'НК 2025: порог 10 000 МРП, ставка 16%')):
        thr, k = porog(kod), koef_k(b, sc, kod)
        ys = [(m * R - (k * R if R > thr else 0)) / 1e6 for R in xs]
        ax.plot([x / 1e6 for x in xs], ys, color=col, lw=2, label=lab)
    ax.set_xlabel('Выручка за год, млн тенге')
    ax.set_ylabel('Прибыль до подоходного налога, млн тенге')
    ax.set_title('Продавец населению: маржа 10%, закупки у плательщиков 60% выручки', fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9, loc='upper left')
    fig.tight_layout()
    fig.savefig(path, facecolor='white')
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    _w('normy_sravnenie.csv', normy())
    _w('setka.csv', setka())
    _w('setka_pokupatel.csv', setka_buyer())
    _w('mertvaya_zona.csv', mertvye_zony())
    _w('rezhim.csv', rezhim())
    _w('populyaciya.csv', populyaciya())
    sub = populyaciya_subekty()
    _w('populyaciya_subekty.csv', sub)
    _w('populyaciya_svodka.csv', svodka_populyacii(sub))
    _w('primery.csv', primery())
    risunok()
    print('КПН', KPN, 'упрощёнка', SIMPL, 'МРП', MRP)
    for r in populyaciya() + svodka_populyacii(sub):
        print(r)


if __name__ == '__main__':
    import sys
    if '--en' in sys.argv[1:]:
        risunok(lang='en')  # только английский рисунок, таблицы не пересчитываются
    else:
        main()
