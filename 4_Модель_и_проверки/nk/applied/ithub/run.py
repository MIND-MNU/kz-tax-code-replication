"""12.10: сетка нагрузки IT-компании по форме, виду услуги и доле персонала. Запуск: python3 -m nk.applied.ithub.run"""
import csv, pathlib
from .model import FORMS, SERVICES, burden

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/ithub"
GRID = (30e6, 43.25e6, 60e6, 100e6, 300e6, 1000e6, 2500e6)      # 43,25 млн = порог НДС 10 000 МРП; 2,595 млрд = предел упрощёнки 600 000 МРП
SHARES = (0.4, 0.6, 0.8)


def grid():
    rows = []
    for R in GRID:
        for p in SHARES:
            for sv in SERVICES:
                for f in FORMS:
                    b = burden(f, R, p, sv)
                    rows.append({'продажи_за_год': round(R), 'доля_персонала': p, 'услуга': sv, 'форма': f, 'доступна': b is not None,
                                 'всего': '' if b is None else round(b['tax']), 'НДС': '' if b is None else round(b['vat']),
                                 'налоги_на_персонал': '' if b is None else round(b['payroll']), 'налоги_с_прибыли_и_дивидендов': '' if b is None else round(b['profit_side']),
                                 'доля_цены': '' if b is None else round(b['share'], 4)})
    return rows


if __name__ == '__main__':
    rows = grid()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'setka.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        if r['доля_персонала'] == 0.6:
            print(r['продажи_за_год'], r['услуга'], r['форма'], r['доля_цены'])
