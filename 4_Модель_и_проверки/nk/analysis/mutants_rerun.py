"""В3-74: перепрогон выживших мутантов против всех тестов (после новых тестов). Вход: csv первого прогона (столбцы как v3_mutants.csv),
выход: тот же csv со столбцом «прогон»: строки «до» как есть, у выживших «до» добавляется строка «после».
Запуск (в копии репозитория): python -m nk.analysis.mutants_rerun вход.csv выход.csv"""
import csv
import os
import sys
from nk.analysis.mutants import ROOT, apply, run_tests, tests_for


def main(src, dst):
    rows = list(csv.reader(open(src, encoding='utf-8')))[1:]
    out = [r + ['до'] for r in rows]
    for m in sorted({r[0] for r in rows}):
        path = os.path.join(ROOT, m)
        orig = open(path, encoding='utf-8').read()
        tests = tests_for(path)
        try:
            for r in rows:
                if r[0] != m or r[5] != 'выжил':
                    continue
                new, kind, line, desc = apply(orig, int(r[1]))
                open(path, 'w', encoding='utf-8').write(new)
                out.append([m, r[1], kind, str(line), desc, 'убит' if run_tests(tests) else 'выжил', 'после'])
        finally:
            open(path, 'w', encoding='utf-8').write(orig)
    with open(dst, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['модуль', 'место', 'вид', 'строка', 'порча', 'итог', 'прогон'])
        w.writerows(out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
