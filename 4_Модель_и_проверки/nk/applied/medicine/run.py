"""12.11: сетка нагрузки НДС клиники по доле освобождённых услуг, доле затрат и году. Запуск: python3 -m nk.applied.medicine.run"""
import csv, pathlib
from .model import clinic, breakeven_input_share, exempt_vs_taxed

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/medicine"


def rows():
    out = []
    for y in (2026, 2027):
        for e in (0.0, 0.25, 0.5, 0.75, 1.0):
            for c in (0.1, 0.2, 0.3, 0.4, 0.5):
                r = clinic(100e6, e, c, y)
                out.append({'год': y, 'ставка': r['rate'], 'доля_освобождённых': e, 'затраты_с_НДС_доля': c, 'НДС_к_уплате': round(r['payable']),
                            'превышение_переносится': round(r['carryover']), 'невозвратный_входной': round(r['not_credited']), 'нагрузка_НДС': round(r['burden']), 'доля_выручки': round(r['burden'] / 100e6, 4),
                            'порог_превышения': round(breakeven_input_share(y), 4), 'лучше': exempt_vs_taxed(100e6, c, y)['better']})
    return out


if __name__ == '__main__':
    r = rows()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'setka.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(r[0])); w.writeheader(); w.writerows(r)
    print(len(r))
