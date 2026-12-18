"""12.17: таблицы подраздела 9.10 -> docs/v4/nedra_ann/*.csv и рисунок publikaciya1/red5/fig/nedra_ann_sravnenie.png (--en: только английский рисунок).
Запуск из корня репозитория: PYTHONHASHSEED=0 python -m nk.applied.nedra_ann.run"""
import csv
import os
from dataclasses import replace

from nk.applied.nedra_ann.model import (ANN_THRESHOLDS, BBL_PER_T, Field, Undertaking, aetr, allocate_general,
                                        allocate_two_contracts, ann_after_tax_per_bbl, compare, dead_zone,
                                        end_of_contract_ann, lifecycle, npv, regret, steady_year)
from nk.subsoil import ant

OUT = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'docs', 'v4', 'nedra_ann')
PRICES = [40, 45, 50, 55, 60, 65, 70, 80, 90, 100, 110, 120, 130, 140, 150]
COSTS = [15, 25, 35, 50]


def r(x, n=2):
    return round(x, n) if isinstance(x, float) else x


def srez():
    rows = []
    cases = [(2026, 'export', 1.0, 1.0), (2027, 'export', 1.0, 1.0), (2026, 'domestic', 1.0, 1.0), (2026, 'domestic', 0.7, 1.0),
             (2027, 'domestic', 1.0, 1.0), (2027, 'domestic', 1.0, 0.5), (2027, 'domestic', 0.7, 0.5)]
    for rules, ch, dr, eq in cases:
        for c in COSTS:
            for p in PRICES:
                f = Field(price=p, cost=c, channel=ch, domestic_ratio=dr, rules=rules, equalizing_coef=eq)
                g, a = steady_year(f, 'general'), steady_year(f, 'ann')
                k = f.tonnes * BBL_PER_T * f.fx
                rows.append({'нормы года': rules, 'канал': ch, 'цена НПЗ к мировой': dr, 'выравнивающий коэф.': eq, 'затраты долл/барр': c,
                             'мировая цена долл/барр': p, 'прибыль до налогов долл/барр': r(g['прибыль до налогов'] / k),
                             'общий: НДПИ': r(g['НДПИ'] / k), 'общий: рентный': r(g['рентный налог'] / k), 'общий: НСП': r(g['НСП'] / k),
                             'общий: КПН': r(g['КПН'] / k), 'общий итого': r(g['государство'] / k),
                             'АНН: ставка %': r(100 * ant.rate(p), 1), 'АНН: налог': r(a['АНН'] / k), 'АНН: КПН': r(a['КПН'] / k),
                             'АНН итого': r(a['государство'] / k), 'разница общий минус АНН': r((g['государство'] - a['государство']) / k),
                             'разница млн тг в год': r((g['государство'] - a['государство']) / 1e6, 0),
                             'выгоднее': compare(f)['выгоднее']})
    return rows


def aetr_tab():
    rows = []
    for rules in (2027, 2026):
        for c in (15, 25, 35):
            for p in [40, 50, 60, 70, 80, 90, 100, 120, 150]:
                f = Field(price=p, cost=c, rules=rules)
                lg, la = lifecycle(f, 'general'), lifecycle(f, 'ann')
                rows.append({'нормы года': rules, 'затраты долл/барр': c, 'мировая цена': p,
                             'NPV до налогов млрд тг': r(npv(lg['база'], f.discount) / 1e9),
                             'AETR общий %': r(aetr(f, 'general'), 1) if aetr(f, 'general') is not None else 'нет',
                             'AETR АНН %': r(aetr(f, 'ann'), 1) if aetr(f, 'ann') is not None else 'нет',
                             'NPV после налогов общий млрд тг': r(npv(lg['после налогов'], f.discount) / 1e9),
                             'NPV после налогов АНН млрд тг': r(npv(la['после налогов'], f.discount) / 1e9)})
    return rows


def porog():
    rows = []
    for c in (15, 25, 35, 45):
        for th in ANN_THRESHOLDS:
            if th <= c:
                continue
            dz = dead_zone(th, c)
            rows.append({'затраты долл/барр': c, 'порог цены': th, 'ставка до %': r(100 * ant.rate(th), 1),
                         'ставка после %': r(100 * ant.rate(th + 0.01), 1),
                         'после налогов на пороге долл/барр': r(ann_after_tax_per_bbl(th, th - c), 3),
                         'после налогов при +0,01 долл/барр': r(ann_after_tax_per_bbl(th + 0.01, th + 0.01 - c), 3),
                         'мёртвая зона долл/барр': r(dz, 2),
                         'скачок АНН млн тг на 1 млн т': r((ant.rate(th + 0.01) - ant.rate(th)) * (th - c) * BBL_PER_T * 1e6 * 500 / 1e6, 0)})
    return rows


def razdelny():
    u = Undertaking()
    rows = [dict(allocate_general(u, m), **{'случай': 'контракт АНН и внеконтрактная деятельность', 'цена': u.price}) for m in (1, 3, 4, 5)]
    rows = [{k: r(v) for k, v in x.items()} for x in rows]
    anns = [x['АНН'] for x in rows]
    rows.append({'случай': 'разница крайних методов (контракт АНН и внеконтрактная)', 'цена': u.price, 'метод': '1 и 4', 'АНН': r(max(anns) - min(anns))})
    # два контракта: АНН (Каспий) и общий порядок; косвенные расходы 5 млрд тг; добыча 1 и 3 млн т, утверждённые запасы 60 и 40 млн т
    for m in (2, 6):
        x = allocate_two_contracts(5e9, (1.0, 3.0), (60.0, 40.0), m, 90.0, 40e9, 0.0, 0.0)
        rows.append({'случай': 'контракт АНН и контракт общего порядка', 'цена': 90.0, 'метод': m,
                     'доля контракта, %': r(100 * x['на контракт АНН'] / 5e9), 'общие на контракт': r(x['на контракт АНН']),
                     'база АНН': r(40e9 - x['на контракт АНН']), 'АНН': r(x['АНН']), 'КПН': '', 'не распределено': ''})
    return rows


def kontrakt_konec():
    rows = []
    for re_reg in (False, True):
        for rd in ('310', '311'):
            for base in (2e9, 0.5e9):
                x = end_of_contract_ann(base, 0.8e9, 90.0, re_reg, rd)
                rows.append({'переоформление на лицензию': re_reg, 'прочтение': rd, 'база до вычета': base, 'баланс группы': 0.8e9,
                             **{k: r(v) for k, v in x.items()}})
    return rows


def sozhalenie():
    rows = []
    f = Field(cost=50, channel='domestic', rules=2026)
    for p0 in (50, 60, 70, 80, 100):
        for p1 in (50, 60, 70, 80, 100, 120):
            x = regret(f, p0, p1)
            rows.append({'поле': 'НПЗ РК, затраты 50, нормы 2026', 'цена при выборе': p0, 'фактическая цена': p1, 'выбрано': x['выбрано'],
                         'потеря млн тг в год': r(x['потеря'] / 1e6, 0)})
    # смена норм 2026 -> 2027 при одной и той же цене (ст. 778 п. 1 пп. 1) и 2), ст. 835, ст. 746)
    for eq in (1.0, 0.5, 0.25):
        for rules in (2026, 2027):
            g = compare(Field(cost=50, channel='domestic', price=100, rules=rules, equalizing_coef=eq))
            rows.append({'поле': f'НПЗ РК, затраты 50, цена 100, нормы {rules}, выравнивающий {eq}', 'цена при выборе': '', 'фактическая цена': 100,
                         'выбрано': g['выгоднее'], 'потеря млн тг в год': r(g['разница'] / 1e6, 0)})
    return rows


def write(name, rows):
    os.makedirs(OUT, exist_ok=True)
    keys = []
    for row in rows:
        for k in row:
            if k not in keys:
                keys.append(k)
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def main():
    out = {'srez.csv': srez(), 'aetr.csv': aetr_tab(), 'porog.csv': porog(), 'razdelny_uchet.csv': razdelny(),
           'kontrakt_konec.csv': kontrakt_konec(), 'sozhalenie.csv': sozhalenie(), 'normy.csv': normy()}
    for k, v in out.items():
        write(k, v)
    risunok()
    return out



def risunok(path=os.path.join(os.path.dirname(__file__), '..', '..', '..', 'publikaciya1', 'red5', 'fig', 'nedra_ann_sravnenie.png'), lang='ru'):
    """Рисунок 9.10: налоги на баррель зрелой добычи по двум маршрутам, затраты 50 долл./барр., нормы 2026 года, экспорт и НПЗ РК.

    lang='en': английский вариант (по умолчанию publikaciya1/red5/en/fig/nedra_ann_sravnenie.png), надписи по словарю
    publikaciya1/red5/en/fig_terminy.csv. Запуск: python -m nk.applied.nedra_ann.run --en (только рисунок, без таблиц)."""
    if lang == 'en':
        import sys
        root = os.path.join(os.path.dirname(__file__), '..', '..', '..')
        sys.path.insert(0, os.path.join(root, 'publikaciya1', 'red5', 'en'))
        import fig_en
        if path == risunok.__defaults__[0]:
            path = os.path.join(root, 'publikaciya1', 'red5', 'en', 'fig', 'nedra_ann_sravnenie.png')
        with fig_en.anglijskij('nedra_ann_sravnenie'):
            risunok(path)
        fig_en.prover()
        return path
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams['font.family'] = 'DejaVu Sans'
    prices = [p / 2 for p in range(80, 301)]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for ax, ch, title in ((axes[0], 'export', 'Экспорт'), (axes[1], 'domestic', 'Продажа на НПЗ Казахстана')):
        g = [compare(Field(price=p, cost=50, channel=ch, rules=2026))['общий долл/барр'] for p in prices]
        a = [compare(Field(price=p, cost=50, channel=ch, rules=2026))['АНН долл/барр'] for p in prices]
        ax.plot(prices, g, color='#1f5fa8', lw=2, label='Общий порядок: НДПИ, рентный налог, НСП, КПН')
        ax.plot(prices, a, color='#c2471b', lw=2, label='АНН и КПН')
        ax.set_title(title)
        ax.set_xlabel('Мировая цена нефти, долл. за баррель')
        ax.grid(alpha=0.3)
    axes[0].set_ylabel('Платежи государству, долл. за баррель')
    axes[0].legend(loc='upper left', fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor='white')
    plt.close(fig)
    return path


def normy():
    """Числа норм, на которые ссылается текст (из ядра и sources/nk)."""
    from nk.subsoil import excess_profit as ep
    rows = [{'показатель': 'глубина верхней точки залежей, не выше', 'значение': 4500, 'единица': 'м', 'норма': 'НК ст. 812 п. 1 пп. 2)'},
            {'показатель': 'глубина нижней точки залежей, не менее', 'значение': 5000, 'единица': 'м', 'норма': 'НК ст. 812 п. 1 пп. 2)'},
            {'показатель': 'срок уведомления о применении АНН', 'значение': ant.NOTICE_DAYS, 'единица': 'календарных дней', 'норма': 'НК ст. 812 п. 1 ч. 3'},
            {'показатель': 'перенос превышения вычетов по сложным морским проектам', 'значение': ant.COMPLEX_MARINE_CARRY_YEARS, 'единица': 'лет', 'норма': 'НК ст. 813 п. 2 ч. 2'},
            {'показатель': 'ставка КПН', 'значение': 20, 'единица': '%', 'норма': 'НК ст. 357 п. 2 пп. 5)'},
            {'показатель': 'понижающий коэффициент НДПИ на внутреннем рынке в 2026 году', 'значение': 0.5, 'единица': '', 'норма': 'НК ст. 778 п. 1 пп. 1) ч. 2'},
            {'показатель': 'налог на сверхприбыль: доля вычетов без налога', 'значение': 100 * ep.OBJECT_THRESHOLD, 'единица': '%', 'норма': 'НК ст. 800'},
            {'показатель': 'налог на сверхприбыль: порог верхнего уровня', 'значение': 100 * ep.TOP_THRESHOLD, 'единица': '% вычетов', 'норма': 'НК ст. 808'},
            {'показатель': 'налог на сверхприбыль: ставка верхнего уровня', 'значение': 100 * ep.TOP_RATE, 'единица': '%', 'норма': 'НК ст. 808'},
            {'показатель': 'точность удельного веса при распределении', 'значение': 0.01, 'единица': '%', 'норма': 'НК ст. 757 п. 12'},
            {'показатель': 'добыча условного месторождения, баррелей в год', 'значение': 1_000_000 * BBL_PER_T, 'единица': 'баррель', 'норма': 'допущения 17-2, 17-3'}]
    from nk.subsoil import ndpi_hc, rent_export
    f0 = Field()
    rows += [{'показатель': 'добыча условного месторождения, т в год', 'значение': f0.tonnes, 'единица': 'т', 'норма': 'допущение 17-2'},
             {'показатель': 'капвложения на т годовой мощности', 'значение': f0.capex_per_t, 'единица': 'долл.', 'норма': 'допущение 17-5'},
             {'показатель': 'курс', 'значение': f0.fx, 'единица': 'тг за долл.', 'норма': 'допущение 17-1'},
             {'показатель': 'ставка НДПИ на нефть 2026, до 1 000 000 т', 'значение': round(100 * ndpi_hc.oil_rate_2026(f0.tonnes), 1), 'единица': '%', 'норма': 'НК ст. 778 п. 1 пп. 1)'}]
    for pr in (40, 50, 60, 100, 150):
        rows.append({'показатель': f'ставка НДПИ на нефть с 2027, до 1 000 000 т, цена {pr}', 'значение': round(100 * ndpi_hc.oil_rate_2027(f0.tonnes, pr), 1), 'единица': '%', 'норма': 'НК ст. 778 п. 1 пп. 2)'})
        rows.append({'показатель': f'ставка рентного налога на экспорт, цена {pr}', 'значение': round(100 * rent_export.rate_for_price(pr), 1), 'единица': '%', 'норма': 'НК ст. 749'})
    for ub, rt, rm in ant.TABLE:
        rows.append({'показатель': f'ставка АНН, цена до {ub} включительно' if ub else 'ставка АНН, цена свыше 150', 'значение': round(100 * rt, 1),
                     'единица': '%', 'норма': 'НК ст. 814 ч. 1'})
        rows.append({'показатель': f'ставка АНН по сложным морским проектам, цена до {ub} включительно' if ub else 'ставка АНН по сложным морским проектам, свыше 150',
                     'значение': round(100 * rm, 1), 'единица': '%', 'норма': 'НК ст. 814 ч. 2'})
    return rows


if __name__ == '__main__':
    import sys
    if '--en' in sys.argv[1:]:
        print(risunok(lang='en'))  # только английский рисунок, таблицы не пересчитываются
    else:
        for k, v in main().items():
            print(k, len(v))
