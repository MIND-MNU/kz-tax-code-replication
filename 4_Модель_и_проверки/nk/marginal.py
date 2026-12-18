"""Предельные ставки: прирост полной нагрузки на тенге прироста дохода, по формам."""
import pathlib
import numpy as np
import pandas as pd
from nk import total
ROOT = pathlib.Path(__file__).resolve().parents[1]


def marginal(f, grid, d=1000.0):
    rows = []
    for x in grid:
        try:
            a, b = f(x), f(x + d)
            rows.append((x, a, (b - a) / d))
        except ValueError:
            rows.append((x, np.nan, np.nan))
    return rows


MZP, MRP = 85000, 4325
# Аналитические границы участков предельной ставки работника (месячная зарплата, тг): СО начинается выше 1 МЗП
# (0,9 w > МЗП), СО достигает потолка 7 МЗП (0,9 w = 7 МЗП), потолок ОПВ и ОПВР 50 МЗП. Берутся точка и точка с запасом в обе стороны.
THRESHOLD_8500 = (8500 * MRP / 12 + 34000 + 129750) / 0.9    # зарплата, при которой облагаемый доход за год достигает 8500 МРП (ИПН 15%)
BREAKPOINTS = [MZP / 0.9, 30 * MRP / 0.88, 7 * MZP / 0.9, 20 * MZP, 40 * MZP, THRESHOLD_8500, 50 * MZP]


def make_grid():
    base = [50e3 * 1.25 ** i for i in range(0, 40)]            # месячная зарплата 50 тыс - 300 млн
    extra = [b + k for b in BREAKPOINTS for k in (-2000.0, 2000.0)]
    return sorted(set(base + extra))


def run():
    grid = make_grid()
    w = pd.DataFrame(marginal(lambda g: total.worker(g * 1.0, months=12)['total'] / 12, grid), columns=['зарплата_мес', 'нагрузка_мес', 'предельная'])
    ipg = pd.DataFrame(marginal(lambda p: total.ip_general(p * 12)['total'] / 12, grid), columns=['прибыль_мес', 'нагрузка_мес', 'предельная'])
    out = ROOT / 'data/results'; out.mkdir(parents=True, exist_ok=True)
    w.to_csv(out / 'marginal_worker.csv', index=False); ipg.to_csv(out / 'marginal_ip_general.csv', index=False)
    return w, ipg


if __name__ == '__main__':
    w, i = run()
    print(w.round(3).to_string()); print(i.round(3).to_string())
