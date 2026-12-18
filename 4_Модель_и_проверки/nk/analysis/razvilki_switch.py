"""11.33 (В3-12 п. 4): перечень функций с переключателем развилки (параметр reading, variant, reading_NNN) и покрытие тестами:
есть ли тест, который вызывает функцию и со значением 'A', и со значением 'B'. Результат data/results/v3_switch.csv."""
import ast
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PARAMS = re.compile(r'^(reading|variant)(_\w+)?$|^\w+_(reading|variant)$')   # В3-15: и суффикс (assembly_reading, cash_variant)
# переключатели развилок с другими именами (В3-15): Р3.4-1, Р2-2, Р2-4-20, Р2-4-2, Р-7, Р-19
OTHER_NAMES = {'same_month', 'so_deductible', 'coef_on_surcharge', 'boundary', 'literal', 'ip_base', 'min_object'}
EXTRA = {('nk/excise/tax.py', 'rate', 'text')}   # В3-28 п. 3: Р3.4-4, переключатель text='rus'|'kaz' (казахский текст ст. 537 п. 6)
NOT_SWITCH = {('nk/analysis/povedenie.py', 'mechanism', 'row_variant')}   # строка таблицы, не развилка


def switches():
    out = []
    for f in sorted((ROOT / 'nk').rglob('*.py')):
        tree = ast.parse(f.read_text(encoding='utf-8'))
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef):
                for a in n.args.args + n.args.kwonlyargs:
                    key = (str(f.relative_to(ROOT)), n.name, a.arg)
                    if (PARAMS.match(a.arg) or a.arg in OTHER_NAMES) and key not in NOT_SWITCH:
                        out.append(key)
    return out + sorted(EXTRA - set(out))


def tested_both(name, param=None):
    """Приближение на уровне файла: тестовый файл упоминает функцию по имени и содержит вызов с переключателем 'B' (reading='B', variant='B', reading_NNN='B').
    Вариант 'A' берётся по умолчанию, поэтому считается проверенным любым вызовом без аргумента. Вызов через псевдоним (f = ...) по имени виден, если имя есть в файле."""
    for t in (ROOT / 'tests').glob('*.py'):
        txt = t.read_text(encoding='utf-8')
        if not re.search(r'\b' + re.escape(name) + r'\b', txt):
            continue
        if re.search(r"""(reading|variant)\w*\s*=\s*['"]B['"]""", txt):
            return True
        # В3-15: вызов функции с вариантом позиционно или кириллическим «Б»: name(..., 'B', ...), name(..., 'Б'), name(..., 'ip_B', ...)
        if re.search(r'\b' + re.escape(name) + r"""\([^)]*['\"](?:(?:\w*_)?[BБ]|period_end)['\"]""", txt):
            return True
        if param == 'text' and re.search(r"""\btext\s*=\s*['\"]kaz['\"]""", txt):
            return True
        if param and not re.match(r'(reading|variant)', param) and re.search(r'\b' + re.escape(param) + r'\s*=', txt):   # переключатель не по имени reading/variant: тест задаёт его явно (В3-15, запуск 12: не только OTHER_NAMES)
            return True
    return False


def run():
    rows = [(m, fn, p, tested_both(fn, p)) for m, fn, p in switches()]
    path = ROOT / 'data' / 'results' / 'v3_switch.csv'
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['модуль', 'функция', 'переключатель', 'оба_варианта_в_тесте'])
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    r = run()
    print(len(r), sum(1 for x in r if x[3]))
