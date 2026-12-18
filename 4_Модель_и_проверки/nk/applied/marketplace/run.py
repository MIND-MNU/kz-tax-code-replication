"""12.6а: таблица нагрузки продавца физлицам. Запуск: python3 -m nk.applied.marketplace.run"""
import csv, pathlib
from .model import SELLERS, LABEL, MRP, burden

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/marketplace"
GRID = (3e6, 6e6, 12e6, 15.57e6, 24e6, 43.25e6, 60e6, 100e6, 300e6, 1000e6)   # 43,25 млн = 10 000 МРП (порог НДС), 15,57 млн = 300 МРП x 12 (предел самозанятого)


def grid():
    rows = []
    for P in GRID:
        for s in SELLERS:
            b = burden(s, P)
            rows.append({'цена_за_год': round(P), 'продавец': s, 'доступен': b is not None, 'НДС': '' if b is None else round(b['vat']),
                         'налоги_дохода_и_соцплатежи': '' if b is None else round(b['income']), 'всего': '' if b is None else round(b['tax']),
                         'доля_цены': '' if b is None else round(b['share'], 4)})
    return rows


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    rows = grid()
    write('setka.csv', rows)
    for r in rows:
        print(r['цена_за_год'], r['продавец'], r['доля_цены'])
