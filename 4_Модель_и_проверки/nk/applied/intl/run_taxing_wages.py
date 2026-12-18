"""12.T3: прогон Taxing Wages для Казахстана: docs/v4/intl/taxing_wages/*.csv и PNG. Запуск: python -m nk.applied.intl.run_taxing_wages

--en: только английский вариант рисунка для перевода статьи ред5 (publikaciya1/red5/en/fig/taxing_wages_razlozhenie.png) по готовой
таблице razlozhenie.csv, без пересчёта и без записи CSV; надписи по словарю publikaciya1/red5/en/fig_terminy.csv."""
import csv
import os
import statistics

from nk.applied.intl import taxing_wages as tw

OUT = os.path.join(tw.ROOT, 'docs', 'v4', 'intl', 'taxing_wages')
IMG = os.path.join(tw.ROOT, 'reports', 'v4')


def w(path, header, rows):
    with open(os.path.join(OUT, path), 'w', newline='', encoding='utf-8') as f:
        c = csv.writer(f)
        c.writerow(header)
        c.writerows(rows)


def main():
    d = tw.load_oecd()
    aw = tw.aw_month_bns_2025()
    # 1. восемь типов: Казахстан и 38 стран
    rows, rank_rows = [], []
    for fam in tw.FAMILIES:
        kz = tw.wedge(fam, aw)
        vals = {c: tw.oecd_value(d, c, 'AV_TW', 'PT_COS_LB', fam.code) for c in tw.COUNTRIES_OECD}
        mr = {c: tw.oecd_value(d, c, 'MR_TW_PE', 'PT_COS_LB', fam.code) for c in tw.COUNTRIES_OECD}
        kz_av, kz_mr = kz['avg_wedge'] * 100, tw.marginal(fam, aw) * 100
        below = sum(1 for v in vals.values() if v < kz_av)
        kz_np, kz_mr_np = kz['avg_wedge_no_pension'] * 100, tw.marginal_no_pension(fam, aw) * 100
        below_np = sum(1 for v in vals.values() if v < kz_np)
        below_mr_np = sum(1 for v in mr.values() if v < kz_mr_np)
        rows.append([fam.code, round(kz_av, 2), round(kz_mr, 2), round(kz['avg_wedge_no_pension'] * 100, 2), round(kz['net_rate'] * 100, 2),
                     round(statistics.median(vals.values()), 2), round(min(vals.values()), 2), round(max(vals.values()), 2), below,
                     round(statistics.median(mr.values()), 2), sum(1 for v in mr.values() if v < kz_mr),
                     below_np, round(kz_mr_np, 2), below_mr_np])
        for k, v in vals.items():
            rank_rows.append([fam.code, k, round(v, 3), round(mr[k], 3)])
    w('klin_po_tipam.csv', ['тип', 'КЗ средний клин %', 'КЗ предельный клин %', 'КЗ средний клин без ОПВ и ОПВР %', 'КЗ ставка на работника %', 'ОЭСР медиана среднего %',
                            'ОЭСР минимум %', 'ОЭСР максимум %', 'стран из 38 с клином ниже КЗ', 'ОЭСР медиана предельного %', 'стран из 38 с предельным ниже КЗ',
                            'стран из 38 с клином ниже КЗ без ОПВ и ОПВР (основной вариант по определению ОЭСР)', 'КЗ предельный клин без ОПВ и ОПВР %',
                            'стран из 38 с предельным ниже КЗ без ОПВ и ОПВР'], rows)
    w('oecd_klin_po_stranam.csv', ['тип', 'страна', 'средний клин %', 'предельный клин %'], rank_rows)
    # 2. разложение клина (как в Taxing Wages): в % затрат на труд
    dec = []
    for fam in tw.FAMILIES:
        k = tw.wedge(fam, aw)
        L = k['labour_cost']
        dec.append([fam.code, round(100 * k['ипн'] / L, 3), round(100 * k['employee_ssc'] / L, 3), round(100 * k['employer_ssc'] / L, 3), round(100 * k['payroll_tax'] / L, 3),
                    round(100 * k['cash'] / L, 3), round(100 * k['avg_wedge'], 3)])
    w('razlozhenie.csv', ['тип', 'ИПН', 'взносы работника (ОПВ, ВОСМС)', 'взносы работодателя (ОПВР, СО, ООСМС)', 'соцналог', 'пособия (минус)', 'клин'], dec)
    # 3. сетка 50-250% AW для одинокого без детей: средний и предельный клин; шаг 1% AW
    grid, over70, cliffs = [], [], []
    for p in range(50, 251):
        fam = tw.Family('x', 'S_C0', p / 100.0, None, 0, False)
        a = tw.wedge(fam, aw)
        m = tw.marginal(fam, aw)
        grid.append([p, round(a['avg_wedge'] * 100, 3), round(m * 100, 3), round(a['net_rate'] * 100, 3)])
        if m > 0.70:
            over70.append(p)
    w('setka_50_250.csv', ['% AW', 'средний клин %', 'предельный клин %', 'ставка на работника %'], grid)
    # 4. мелкий шаг по зарплате (1000 тг в месяц, от 1 МЗП до 4 AW): обрыв = прирост налогов больше прироста затрат (клин за шаг > 100%) или выше 70%
    step = 1000.0
    prev = None
    fine = []
    g = tw.total.P.mzp
    while g <= 4 * aw:
        r = tw.total.worker(g)
        lab = g * 12 + sum(r['taxes'][x] for x in ('ОПВР', 'СО', 'ООСМС', 'СН'))
        tax = sum(r['taxes'].values())
        if prev:
            dm = (tax - prev[1]) / (lab - prev[0])
            fine.append([g, round(dm * 100, 2)])
            if dm > 0.70:
                cliffs.append((g, round(dm * 100, 1)))
        prev = (lab, tax)
        g += step
    w('predelnyi_melkij_shag.csv', ['зарплата в месяц, тг', 'предельный клин за шаг 1000 тг, %'], fine)
    mx = max(fine, key=lambda r: r[1])
    mn = min(fine, key=lambda r: r[1])
    summary = {'aw': aw, 'over70_percent_aw': over70, 'cliffs_over70': cliffs[:10], 'max_marginal_fine': mx, 'min_marginal_fine': mn}
    print(summary)
    # 5. чувствительность к AW +-10%
    sens = []
    for k in (0.9, 1.0, 1.1):
        for fam in tw.FAMILIES:
            x = tw.wedge(fam, aw * k)
            sens.append([k, fam.code, round(x['avg_wedge'] * 100, 2), round(tw.marginal(fam, aw * k) * 100, 2)])
    w('chuvstvitelnost_aw.csv', ['множитель AW', 'тип', 'средний клин %', 'предельный клин %'], sens)
    # 6. семейный эффект: клин одинокого 100% минус клин семьи 100% с двумя детьми (один работает)
    fam_eff = []
    for c in tw.COUNTRIES_OECD:
        s = tw.oecd_value(d, c, 'AV_TW', 'PT_COS_LB', 'S_C0_100')
        f = tw.oecd_value(d, c, 'AV_TW', 'PT_COS_LB', 'C_C2_100_0')
        fam_eff.append([c, round(s, 2), round(f, 2), round(s - f, 2)])
    k0 = tw.wedge(tw.FAMILIES[1], aw)['avg_wedge'] * 100
    k1 = tw.wedge(tw.FAMILIES[4], aw)['avg_wedge'] * 100
    fam_eff.append(['KAZ', round(k0, 2), round(k1, 2), round(k0 - k1, 2)])
    w('semeinyi_effekt.csv', ['страна', 'клин одинокого 100% AW', 'клин семьи с 2 детьми, один работает, 100% AW', 'разница (п.п.)'], fam_eff)
    plot(dec)
    return summary


def plot_en(out=None):
    """Английский вариант рисунка по razlozhenie.csv (числа те же, что у русского рисунка)."""
    import sys
    with open(os.path.join(OUT, 'razlozhenie.csv'), encoding='utf-8', newline='') as f:
        dec = [[r[0]] + [float(x) for x in r[1:]] for r in list(csv.reader(f))[1:]]
    sys.path.insert(0, os.path.join(tw.ROOT, 'publikaciya1', 'red5', 'en'))
    import fig_en
    with fig_en.anglijskij('taxing_wages_razlozhenie'):
        plot(dec, out or os.path.join(tw.ROOT, 'publikaciya1', 'red5', 'en', 'fig'))
    fig_en.prover()


def plot(dec, img=IMG):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.font_manager as fm
    for d in (os.path.expanduser('~/Library/Fonts'), '/Library/Fonts'):   # шрифт как у прежнего PNG (Inter), иначе DejaVu
        for wgt in ('400', '500', '600'):
            f = os.path.join(d, 'Inter-%s.ttf' % wgt)
            if os.path.exists(f):
                fm.fontManager.addfont(f)
    plt.rcParams['font.sans-serif'] = ['Inter', 'DejaVu Sans']
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    # 11.12.2026: подписи столбцов без подчёркиваний кода (S_C2_100_67 -> «S, C2, 100/67»: тип, дети, заработок в % AW)
    labels = [', '.join(r[0].split('_')[:2] + ['/'.join(r[0].split('_')[2:])]) for r in dec]
    bottom = [0.0] * len(dec)
    for i, (name, color) in enumerate([('ИПН', '#4c78a8'), ('взносы работника', '#f58518'), ('взносы работодателя', '#54a24b'), ('соцналог', '#b279a2')], start=1):
        vals = [r[i] for r in dec]
        ax.bar(labels, vals, bottom=bottom, label=name, color=color)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_ylabel('% затрат на труд')
    ax.set_title('Казахстан: разложение налогового клина по типам семей ОЭСР (с ОПВ и ОПВР; нормы 2026, AW 2025)', fontsize=10)
    # 10.12.2026: легенда в углу закрывала последний столбец; запас сверху и легенда в одну строку над столбцами
    ax.set_ylim(0, max(bottom) * 1.2)
    ax.legend(fontsize=8, ncol=4, loc='upper center', frameon=False)
    plt.xticks(rotation=30, ha='right', fontsize=8)
    plt.tight_layout()
    os.makedirs(img, exist_ok=True)
    plt.savefig(os.path.join(img, 'taxing_wages_razlozhenie.png'))
    plt.close(fig)


if __name__ == '__main__':
    import sys
    if '--en' in sys.argv[1:]:
        plot_en()
    else:
        main()
