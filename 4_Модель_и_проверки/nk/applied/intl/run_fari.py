"""12.T7: расчёт AETR, IRR и денежных потоков по методу FARI для Казахстана (типовое месторождение: золото, медь, нефть).
Запуск: python3 -m nk.applied.intl.run_fari
Пишет docs/v4/intl/fari/*.csv. Метод не проверен (см. модуль fari.py и docs/v4/metodika.md, раздел 12.T7)."""
import csv
import os
from dataclasses import replace

from nk.applied.intl.fari import Project, flows, summary

OUT = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'docs', 'v4', 'intl', 'fari')

BASE = {
    'gold': dict(capacity=120_000, price=2800, cost=1600, capex_per_unit=1500),     # F-6, F-7 (затраты как в nk/applied/zoloto)
    'copper': dict(capacity=60_000, price=10_000, cost=5_000, capex_per_unit=15_000),  # F-9, F-10, F-12
    'oil': dict(capacity=1_000_000, price=60, cost=25, capex_per_unit=1_200),       # F-14, F-15, F-18
}
PRICE_GRID = {
    'gold': [1500, 2000, 2500, 2800, 3000, 3500],
    'copper': [6000, 8000, 10000, 12000],
    'oil': [40, 50, 60, 70, 80, 90, 100, 110, 120],     # граничные цены таблицы ст. 778 (шаг 10)
}
REGIMES = {'gold': ['ndpi', 'royalty'], 'copper': ['ndpi', 'royalty'], 'oil': ['ndpi']}


def project(product, regime, **over):
    return Project(product=product, regime=regime, **{**BASE[product], **over})


def price_table():
    rows = []
    for product in ('gold', 'copper', 'oil'):
        for regime in REGIMES[product]:
            for price in PRICE_GRID[product]:
                s = summary(project(product, regime, price=price))
                rows.append({k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items()})
    return rows


def sensitivity():
    rows = []
    for product in ('gold', 'copper', 'oil'):
        regime = REGIMES[product][0]
        cases = [('базовый', {}), ('дисконт 6%', {'discount': 0.06}), ('дисконт 10%', {'discount': 0.10}),
                 ('затраты +20%', {'cost': BASE[product]['cost'] * 1.2}), ('затраты -20%', {'cost': BASE[product]['cost'] * 0.8}),
                 ('капвложения +30%', {'capex_per_unit': BASE[product]['capex_per_unit'] * 1.3}),
                 ('капвложения -30%', {'capex_per_unit': BASE[product]['capex_per_unit'] * 0.7})]
        for name, over in cases:
            p = project(product, regime, **over)
            s = summary(p)
            rows.append({'продукт': product, 'режим': regime, 'случай': name, 'цена': p.price,
                         'AETR, %': round(s['AETR, %'], 2) if s['AETR, %'] is not None else 'нет (NPV базы <= 0)',
                         'IRR до налогов, %': round(s['IRR до налогов, %'], 2) if s['IRR до налогов, %'] is not None else 'нет',
                         'IRR после налогов, %': round(s['IRR после налогов, %'], 2) if s['IRR после налогов, %'] is not None else 'нет'})
    return rows


def write(name, rows):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def flow_rows(p):
    f = flows(p)
    keys = list(f.keys())
    out = []
    for t in range(len(f[keys[0]])):
        row = {'год_индекс': t}
        for k in keys:
            row[k + ', млн тг'] = round(f[k][t] / 1e6, 3)
        out.append(row)
    return out


def main():
    pt = price_table()
    write('aetr_po_cene.csv', pt)
    write('chuvstvitelnost.csv', sensitivity())
    for product in ('gold', 'copper', 'oil'):
        for regime in REGIMES[product]:
            write(f'potok_{product}_{regime}.csv', flow_rows(project(product, regime)))
    for r in pt:
        print(r)


if __name__ == '__main__':
    main()
