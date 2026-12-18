"""Г3-42: чувствительность индексов Какуани и Суитса к доле работающих получателей пенсии (в популяции их нет: pension_year только у inactive).
Допущение (калибровка приблизительная): доля f домохозяйств с работником, где работник получает пенсию, выбирается случайно (зерно 11); заработок работника
принят за ОПВ / 0,1 в год (потолок взноса не учитывается, у зарплат выше 50 МЗП занижает); нагрузка меняется на gorizont.pensioner_worker_direct (Соцкодекс ст. 248 п. 3 пп. 1),
закон об ОСМС ст. 26 п. 1 пп. 7), ст. 27 п. 3 пп. 1), ст. 28 п. 7 пп. 1)). Один работник на домохозяйство."""
import numpy as np
import pandas as pd
from nk.analysis import gorizont
from nk.analysis.raspredelenie import indices
ROOT = __import__('pathlib').Path(__file__).resolve().parents[2]
SHARES = (0.0, 0.05, 0.10, 0.20)


def run():
    d = pd.read_csv(ROOT / 'data/results/v3_nagruzka.csv')
    h = d[(d.kind == 'hh') & (d.archetype == 'base') & (d.econ_income > 0)].copy()
    w = h[h.statuses.str.contains('worker') & (h['tax:ОПВ'] > 0)].copy()
    delta = {i: gorizont.pensioner_worker_direct(float(r['tax:ОПВ']) / 0.1 / 12) for i, r in w.iterrows()}
    rng = np.random.default_rng(11)
    order = rng.permutation(w.index.to_numpy())
    rows = []
    for f in SHARES:
        pick = order[:int(round(f * len(w)))]
        tax = h.total_direct.copy()
        for i in pick:
            tax[i] += delta[i]
        ix = indices(h.econ_income.to_numpy(), tax.to_numpy())
        rows.append({'share_working_pensioners': f, 'n_households': len(pick), 'direct_total': float(tax.sum()), **ix})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / 'data/results/v3_rabotayushchie_pensionery.csv', index=False)
    return out, len(w), len(h)


if __name__ == '__main__':
    o, nw, nh = run()
    print(nw, nh); print(o.to_string())
