"""12.7: сетка разрыва НДС по сроку оплаты заказчиком и авансу. Запуск: python3 -m nk.applied.construction.run"""
import csv, pathlib
from .model import peak_gap, unpaid_correction

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/construction"
LAGS = (0, 30, 60, 75, 90, 120, 180, 270, 365)
ADVS = (0.0, 0.1, 0.3)
MONTHS = (6, 12, 24)


def breakeven_lag(months=12, adv=0.0):
    """Наименьший срок оплаты в днях, при котором пик разрыва больше нуля."""
    for lag in range(0, 800):
        if peak_gap(lag_days=lag, months=months, adv=adv)['gap'] > 1:
            return lag
    return None


def grid():
    rows = []
    for m in MONTHS:
        for a in ADVS:
            for lag in LAGS:
                r = peak_gap(lag_days=lag, adv=a, months=m)
                rows.append({'месяцев_работ': m, 'аванс_доля': a, 'срок_оплаты_дней': lag, 'пик_разрыва_НДС': round(r['gap']), 'дата_пика': r['gap_date'] or '',
                             'НДС_начислен': round(r['vat_out']), 'зачёт_входного': round(r['vat_in']), 'НДС_к_уплате': round(r['vat_net']),
                             'первый_срок_с_разрывом_дней': breakeven_lag(m, a)})
    return rows


def unpaid_rows():
    out = []
    for rate in (0.12, 0.20, 0.30):
        u = unpaid_correction(annual_rate=rate)
        out.append({'ставка_год': rate, 'НДС_начислен': round(u['vat']), 'первое_право_корректировки': u['first_right'], 'последний_эффект_в_бюджете': u['last_effect'],
                    'средний_срок_кредита_дней': round(u['avg_days']), 'стоимость_кредитования_бюджета': round(u['cost'])})
    return out


if __name__ == '__main__':
    rows = grid()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'setka.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for m in MONTHS:
        for a in ADVS:
            print(m, a, breakeven_lag(m, a))
    u = unpaid_rows()
    with open(OUT / 'neoplata_st465.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(u[0])); w.writeheader(); w.writerows(u)
