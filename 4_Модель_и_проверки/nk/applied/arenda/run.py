"""12.8а: таблицы нагрузки арендодателя жилья. Запуск: python3 -m nk.applied.arenda.run"""
import csv, pathlib
from .model import FORMS, burden

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/arenda"
AREA = 60.0     # допущение: площадь квартиры, кв. м (только для пересчёта на кв. м)


def grid():
    rows = []
    for V in (10e6, 20e6, 40e6, 80e6, 160e6):
        for y in (0.04, 0.06, 0.08):
            for f in FORMS:
                b = burden(f, V, y * V)
                rows.append({'V': V, 'yield': y, 'form': f, 'rent': b['rent_total'], 'income_and_social': round(b['income_tax_and_social']),
                             'property': round(b['property']), 'vat': round(b['vat']), 'total': round(b['total']),
                             'share': round(b['share_of_rent'], 4), 'per_m2': round(b['total'] / AREA)})
    return rows


def portfolio():
    rows = []
    for n in range(1, 26):
        for f in FORMS:
            b = burden(f, 40e6, 2.4e6, n)
            rows.append({'n': n, 'form': f, 'rent': b['rent_total'], 'vat': round(b['vat']), 'total': round(b['total']), 'share': round(b['share_of_rent'], 4)})
    return rows


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    write('setka.csv', grid())
    write('portfel.csv', portfolio())
