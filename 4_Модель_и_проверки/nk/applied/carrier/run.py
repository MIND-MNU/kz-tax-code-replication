"""12.12: таблица рейсов и грузовика. Запуск: python3 -m nk.applied.carrier.run"""
import csv, pathlib
from .model import LEGS, LABEL, burden, truck_year

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/carrier"


def rows():
    out = []
    for leg in LEGS:
        for share in (0.3, 0.5, 0.7):
            b = burden(leg, 1_000_000, share)
            out.append({'рейс': leg, 'описание': LABEL[leg], 'доля_затрат_с_НДС': share, 'нулевая_ставка': b['zero'], 'НДС_начислен': round(b['vat_out']), 'зачёт': round(b['vat_in']),
                        'НДС_нетто_на_1_млн': round(b['vat_net']), 'цена_для_заказчика': round(b['price_buyer'])})
    return out


if __name__ == '__main__':
    r = rows()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'setka.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(r[0])); w.writeheader(); w.writerows(r)
    t = []
    for leg in LEGS:
        for d in (110, 168, 365):
            y = truck_year(leg, refund_delay_days=d)
            t.append({'рейс': leg, 'срок_возврата_дней': d, 'НДС_нетто_за_год': round(y['vat_net']), 'к_возврату': round(y['refund']), 'заморожено_в_среднем': round(y['locked_avg']),
                      'транспортный_налог': round(y['transport_tax']), 'доля_выручки': round(y['tt_share'], 5)})
    with open(OUT / 'gruzovik.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(t[0])); w.writeheader(); w.writerows(t)
    for x in t:
        if x['срок_возврата_дней'] == 168: print(x)
