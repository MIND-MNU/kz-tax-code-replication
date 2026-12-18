"""Этап 11, п. 11.15в: вычеты как рычаг. В НК 2025 нет вычетов на ипотеку, лечение и обучение (ст. 404: только социальные для лиц с инвалидностью и опекунов,
ст. 403: базовый 30 МРП в месяц, ст. 402: ОПВ и ВОСМС). Считаем, сколько налога вычет реально экономит работнику в зависимости от зарплаты (кому достаётся льгота)
и выгоду выбора родителя, на которого заявляется вычет за ребёнка с инвалидностью (ст. 404 п. 1 пп. 3): «одним из родителей»)."""
import pathlib
import pandas as pd
from nk.ipn.worker import withhold_year

ROOT = pathlib.Path(__file__).resolve().parents[2]


def saving(monthly_gross: float, group: str) -> float:
    # Экономия от вычета НК ст. 404 п. 1 у одного и того же лица (I11a, замечание E7): ВОСМС одинаков в обоих расчётах. Лицо с инвалидностью
    # (inv12, inv3) ВОСМС не платит (закон об ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12)) и без вычета; было: база без вычета с ВОСМС,
    # и «экономия» включала потерю вычета ВОСМС (3 000 000 в месяц: 2 121 700 вместо 2 162 500).
    vx = 'st26' if group in ('inv12', 'inv3') else None
    a = sum(r.ipn_withheld for r in withhold_year([monthly_gross] * 12, vosms_exempt=vx))
    b = sum(r.ipn_withheld for r in withhold_year([monthly_gross] * 12, social_group=group, vosms_exempt=vx))
    return a - b


def table(levels=(100_000, 200_000, 400_000, 800_000, 1_500_000, 3_000_000, 6_000_000, 12_000_000)):
    rows = []
    for g in levels:
        for grp, name, size in (('inv12', '5000 МРП (инвалидность 1, 2 группы)', 5000 * 4325), ('other', '882 МРП (пп. 2), 3))', 882 * 4325)):
            s = saving(g, grp)
            rows.append({'зарплата в месяц': g, 'вычет': name, 'размер вычета за год': size, 'экономия ИПН за год': s, 'доля использованного вычета': s / (size * 0.10) if size else 0.0})
    return pd.DataFrame(rows)


if __name__ == '__main__':
    t = table()
    t.to_csv(ROOT / 'data/results/v3_vychety.csv', index=False)
    pd.set_option('display.width', 200)
    print(t.round(3).to_string())
