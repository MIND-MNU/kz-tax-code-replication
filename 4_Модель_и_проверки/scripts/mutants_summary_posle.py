"""Т-7 (В3-96 п. 3): сводка прогонов мутантов из data/results/v3_mutants.csv.
По каждому модулю берётся последний блок строк «после» (последний подряд идущий блок
одного модуля с признаком «после» или «В3-100»); дубли «до» учитываются как есть.
Печатает таблицу Markdown. Запуск из корня: python3 scripts/mutants_summary_posle.py"""
import csv
from collections import OrderedDict

SRC = 'data/results/v3_mutants.csv'


def summary(path=SRC):
    rows = [r for r in csv.reader(open(path, encoding='utf-8')) if r][1:]
    last = OrderedDict()
    for r in rows:
        if len(r) < 7 or r[6] not in ('после', 'В3-100'):
            continue
        last.setdefault(r[0], {})[r[1]] = r[5]  # последняя запись по месту выигрывает
    out = []
    for m, d in sorted(last.items()):
        out.append((m, len(d), sum(v == 'выжил' for v in d.values())))
    return out


if __name__ == '__main__':
    t = summary()
    print('| модуль | мест (последний прогон «после») | выжило |')
    print('|---|---|---|')
    for m, n, s in t:
        print(f'| {m} | {n} | {s} |')
    print(f'| итого | {sum(x[1] for x in t)} | {sum(x[2] for x in t)} |')
