"""12.9: таблицы. Запуск: python3 -m nk.applied.zoloto.run"""
import csv, pathlib
from .model import Miner, burden, PRODUCTS
OUT = pathlib.Path(__file__).resolve().parents[3] / 'docs/v4/zoloto'
PRICES = (1800, 2200, 2600, 2800, 2800.01, 3000, 3000.01, 3200, 3400, 3600, 3800, 3800.01, 4200, 5000)


def w(name, rows):
    with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)


def main():
    rows = []
    for p in PRICES:
        for lic, prod in (('old', 'metal'), ('new', 'metal'), ('new', 'concentrate'), ('new', 'ore')):
            b = burden(Miner(oz=50_000, price_usd=p, licence=lic, product=prod, payable=0.85 if prod != 'metal' else 1.0))
            rows.append({'цена_usd': p, 'лицензия': lic, 'продукт': prod, 'выручка': round(b['выручка']), 'налог_на_недра': round(b['налог на недра']),
                         'КПН': round(b['КПН']), 'всего': round(b['всего']), 'доля_выручки': round(b['доля_выручки'], 4), 'чистая_прибыль': round(b['чистая прибыль'])})
    w('setka_cena.csv', rows)
    cl = []
    for lo, hi in ((2800, 2800.01), (3000, 3000.01), (3200, 3200.01), (3400, 3400.01), (3600, 3600.01), (3800, 3800.01)):
        a, b = burden(Miner(oz=50_000, price_usd=lo)), burden(Miner(oz=50_000, price_usd=hi))
        cl.append({'порог_usd': lo, 'налог_до': round(a['всего']), 'налог_после': round(b['всего']), 'скачок_тг': round(b['всего'] - a['всего']),
                   'чистая_прибыль_до': round(a['чистая прибыль']), 'чистая_прибыль_после': round(b['чистая прибыль']),
                   'прибыль_после_минус_до': round(b['чистая прибыль'] - a['чистая прибыль'])})
    w('obryvy.csv', cl)
    sens = []
    for cost in (1200, 1600, 2000, 2400):
        for lic in ('old', 'new'):
            b = burden(Miner(oz=50_000, price_usd=2800, cost_usd=cost, licence=lic))
            sens.append({'затраты_usd': cost, 'лицензия': lic, 'налог': round(b['всего']), 'чистая_прибыль': round(b['чистая прибыль']),
                         'доля_налога_в_марже': round(b['доля_налога_в_маржe'], 4)})
    w('chuvstvitelnost_zatraty.csv', sens)


if __name__ == '__main__':
    main()
