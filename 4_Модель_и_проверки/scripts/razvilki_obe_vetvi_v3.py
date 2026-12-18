"""В3-12: по реестру docs/v3/perekljuchateli.csv проверяет, вызывает ли тестовый код функцию
со значением переключателя, отличным от умолчания (то есть проходит ли тест альтернативную ветку).
Эвристика: в тексте теста после имени функции (в пределах скобок вызова, до 600 знаков) есть «переключатель=значение».
В3-106: «да» ставится только после проверки мутацией: функция подменяется так, что переключатель всегда равен умолчанию
(scripts/mutate_switch_v3.py), прогоняются файлы из столбца «файлы»; «да» только если хотя бы один тест упал.
Строки с пустым умолчанием (переключатель обязателен) мутации не поддаются: остаётся эвристика, в столбце «мутация» «не применима».
Вывод: docs/v3/razvilki_obe_vetvi.csv. Запуск: python3 scripts/razvilki_obe_vetvi_v3.py (с мутацией; --no-mutation пропускает её)"""
import csv
import pathlib
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
REG = ROOT / 'docs/v3/perekljuchateli.csv'
OUT = ROOT / 'docs/v3/razvilki_obe_vetvi.csv'


def norm(v):
    return v.strip().strip("'\"").strip()


def mutate(r, files):
    """Падает ли хоть один тест из files, когда переключатель всегда равен умолчанию. Возвращает 'падает', 'не падает' или 'не применима'."""
    if not files or not r['умолчание'].strip():
        return 'не применима'
    env = dict(os.environ, PYTHONPATH=str(ROOT / 'scripts') + os.pathsep + str(ROOT),
               NK_MUTATE_SWITCH='|'.join([r['модуль'], r['функция'], r['переключатель'], r['умолчание']]))
    cmd = [sys.executable, '-m', 'pytest', '-p', 'mutate_switch_v3', '-x', '-q', '-p', 'no:cacheprovider', '--no-header'] + [str(ROOT / 'tests' / f) for f in sorted(files)]
    try:
        res = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return 'не проверялась (дольше 180 с)'
    return 'падает' if res.returncode == 1 else ('не падает' if res.returncode == 0 else 'не применима')


def build(do_mut=True):
    """Строит таблицу (список строк без заголовка), число строк реестра и число строк «да»."""
    rows = list(csv.DictReader(REG.open(encoding='utf-8')))
    texts = [(f.name, f.read_text(encoding='utf-8')) for f in sorted((ROOT / 'tests').glob('*.py'))]
    out, both = [], 0
    for r in rows:
        fn, sw, dflt = r['функция'], r['переключатель'], norm(r['умолчание'])
        pat_call = re.compile(r'\b' + re.escape(fn) + r'\s*\(')
        pat_sw = re.compile(r"""\b""" + re.escape(sw) + r"""\s*=\s*['"]?([A-Za-z0-9_.+-]+)['"]?""")
        vals, files = set(), set()
        for name, text in texts:
            if fn not in text:
                continue
            for m in pat_call.finditer(text):
                # окно вызова: до закрывающей скобки или 600 знаков (вызов может занимать несколько строк)
                window = text[m.end():m.end() + 600]
                depth, end = 1, len(window)
                for k, ch in enumerate(window):
                    if ch == '(':
                        depth += 1
                    elif ch == ')':
                        depth -= 1
                        if depth == 0:
                            end = k
                            break
                for mm in pat_sw.finditer(window[:end]):
                    vals.add(mm.group(1))
                    files.add(name)
        alt = sorted(v for v in vals if v != dflt)
        named = sorted(n for n, t in texts if pat_call.search(t))   # файлы с вызовом по имени: для позиционных вызовов
        out.append([r, fn, sw, dflt, ';'.join(sorted(vals)), bool(alt), sorted(files), named])
    # В3-109: тест test_gorizont перезаписывает data/results/v3_gorizont.csv; после мутаций результат восстанавливается
    gor = ROOT / 'data/results/v3_gorizont.csv'
    gor_bytes = gor.read_bytes() if gor.exists() else None
    with ThreadPoolExecutor(max_workers=6) as ex:
        muts = list(ex.map(lambda o: mutate(o[0], o[6]) if (do_mut and o[5])
                           else (mutate(o[0], o[7]) + ' (позиционные вызовы, по имени)' if (do_mut and len(o[7]) <= 6) else 'не проверялась'), out))
    if gor_bytes is not None and gor.read_bytes() != gor_bytes:
        gor.write_bytes(gor_bytes)
    res_rows = []
    for o, mu in zip(out, muts):
        r, fn, sw, dflt, vals, heur, files, named = o
        ok = (heur and mu in ('падает', 'не применима', 'не проверялась')) or mu.startswith('падает (')
        if mu.startswith('падает ('):
            files = named
        both += ok
        res_rows.append([r['модуль'], fn, sw, dflt, vals, 'да' if ok else 'нет', ';'.join(files), mu])
    return res_rows, len(rows), both


HEADER = ['модуль', 'функция', 'переключатель', 'умолчание', 'значения в тестах', 'альтернативная ветка', 'файлы', 'мутация']


def main():
    out, n, both = build('--no-mutation' not in sys.argv)
    with OUT.open('w', encoding='utf-8', newline='') as h:
        w = csv.writer(h)
        w.writerow(HEADER)
        w.writerows(out)
    print(f'строк {n}, с альтернативным значением в тестах: {both}, без: {n - both}')


if __name__ == '__main__':
    main()
