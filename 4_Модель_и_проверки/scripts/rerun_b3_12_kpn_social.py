"""Т-7: перепрогон выживших «до» по nk/kpn/* и nk/social/* с пакетом hypothesis (после В3-74).
Вход и выход: data/results/v3_mutants.csv (строки «после» дописываются в конец).
Запуск из корня репозитория: python3 scripts/rerun_b3_12_kpn_social.py"""
import csv
import os
from nk.analysis.mutants import ROOT, apply, run_tests, tests_for

SRC = 'data/results/v3_mutants.csv'
PREFIX = ('nk/kpn/', 'nk/social/')


def main():
    rows = [r for r in csv.reader(open(SRC, encoding='utf-8')) if r]
    head, body = rows[0], rows[1:]
    todo = [r for r in body if len(r) == 7 and r[6] == 'до' and r[5] == 'выжил' and r[0].startswith(PREFIX)]
    done = {(r[0], r[1]) for r in body if len(r) == 7 and r[6] == 'после'}
    new = []
    for m in sorted({r[0] for r in todo}):
        path = os.path.join(ROOT, m)
        orig = open(path, encoding='utf-8').read()
        tests = tests_for(path)
        try:
            for r in todo:
                if r[0] != m or (m, r[1]) in done:
                    continue
                mutant, kind, line, desc = apply(orig, int(r[1]))
                open(path, 'w', encoding='utf-8').write(mutant)
                ok = run_tests(tests)
                new.append([m, r[1], kind, str(line), desc, 'убит' if ok else 'выжил', 'после'])
                print(m, r[1], kind, line, desc, 'убит' if ok else 'выжил', flush=True)
        finally:
            open(path, 'w', encoding='utf-8').write(orig)
    with open(SRC, 'a', newline='', encoding='utf-8') as f:
        csv.writer(f).writerows(new)
    print('added', len(new))


if __name__ == '__main__':
    main()
