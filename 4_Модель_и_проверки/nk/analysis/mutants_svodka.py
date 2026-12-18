"""В3-34 п. 2: таблица по модулям из data/results/v3_mutants.csv (мест проверено, убито, выжило, доля выживших) и список выживших.
Запуск: python -m nk.analysis.mutants_svodka [файл csv] [файл md]."""
import pathlib
import sys
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]


def svodka(csv_path, sites_total=None):
    d = pd.read_csv(csv_path)
    if 'прогон' in d:
        d = d[d['прогон'] == 'до']      # перепрогоны после новых тестов в отдельном столбце, в свод идёт первый прогон
    g = d.groupby('модуль').agg(мест=('итог', 'size'), убито=('итог', lambda x: int((x == 'убит').sum())), выжило=('итог', lambda x: int((x == 'выжил').sum())))
    g['доля выживших'] = (g['выжило'] / g['мест']).round(3)
    if sites_total:
        g['мест в модуле'] = [sites_total.get(m, None) for m in g.index]
    return d, g.reset_index()


def to_md(g, d):
    lines = ['| модуль | проверено | убито | выжило | доля выживших |', '|---|---|---|---|---|']
    for r in g.itertuples(index=False):
        lines.append(f'| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4] * 100:.1f}% |')
    t = g[['мест', 'убито', 'выжило']].sum()
    lines.append(f'| итого | {t["мест"]} | {t["убито"]} | {t["выжило"]} | {t["выжило"] / t["мест"] * 100:.1f}% |')
    return '\n'.join(lines)


if __name__ == '__main__':
    src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data/results/v3_mutants.csv'
    d, g = svodka(src)
    print(to_md(g, d))
