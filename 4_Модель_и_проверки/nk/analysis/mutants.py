"""Пункт 11.32: мутационная проверка. Нормы в коде портятся по одной (константа, знак сравнения,
арифметика, and/or, min/max), для каждой порчи гоняются тесты, которые импортируют модуль.
Мутант выжил: тесты не заметили порчу нормы. Запуск: python -m nk.analysis.mutants nk/ipn/worker.py ...
Файл возвращается из исходного текста в памяти, git не нужен."""
import ast, os, random, re, subprocess, sys, tempfile, glob, csv, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def tests_for(path):
    rel = os.path.relpath(path, ROOT)[:-3].replace(os.sep, '.')
    pkg, _, mod = rel.rpartition('.')
    pat = re.compile(r'\b' + re.escape(rel) + r'\b|from\s+' + re.escape(pkg) + r'\s+import[^\n]*\b' + re.escape(mod) + r'\b')
    out = []
    excl = [x for x in os.environ.get('EXCLUDE_TESTS', '').split(',') if x]
    for t in sorted(glob.glob(os.path.join(ROOT, 'tests', 'test_*.py'))):
        if os.path.basename(t) in excl:
            continue
        if pat.search(open(t, encoding='utf-8').read()):
            out.append(t)
    return out


CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
ARI = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}
BOOL = {ast.And: ast.Or, ast.Or: ast.And}


def sites(tree):
    """Список (вид, узел) допустимых мест порчи; докстроки и f-строки пропускаем."""
    skip = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(n.body[0].value, ast.Constant):
            skip.add(id(n.body[0].value))
        if isinstance(n, ast.JoinedStr):
            for c in ast.walk(n):
                skip.add(id(c))
    res = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and id(n) not in skip and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            res.append(('const', n))
        elif isinstance(n, ast.Compare) and type(n.ops[0]) in CMP:
            res.append(('cmp', n))
        elif isinstance(n, ast.BinOp) and type(n.op) in ARI:
            res.append(('ari', n))
        elif isinstance(n, ast.BoolOp) and type(n.op) in BOOL:
            res.append(('bool', n))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('min', 'max'):
            res.append(('minmax', n))
    return res


def apply(src, idx):
    tree = ast.parse(src)
    kind, n = sites(tree)[idx]
    line = n.lineno
    if kind == 'const':
        v = n.value
        n.value = (v + 1) if isinstance(v, int) else v * 1.1 + 0.001
        desc = f'{v} -> {n.value}'
    elif kind == 'cmp':
        old = type(n.ops[0]); n.ops[0] = CMP[old](); desc = f'{old.__name__} -> {CMP[old].__name__}'
    elif kind == 'ari':
        old = type(n.op); n.op = ARI[old](); desc = f'{old.__name__} -> {ARI[old].__name__}'
    elif kind == 'bool':
        old = type(n.op); n.op = BOOL[old](); desc = f'{old.__name__} -> {BOOL[old].__name__}'
    else:
        n.func.id = 'max' if n.func.id == 'min' else 'min'; desc = 'min/max swap'
    return ast.unparse(ast.fix_missing_locations(tree)), kind, line, desc


def run_status(tests):
    """'убит' только при коде pytest 1 (тест упал); коды 2-5 и тайм-аут: 'ошибка прогона'; код 0: 'выжил' (В3-96 п. 1)."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPYCACHEPREFIX=tempfile.mkdtemp())
    try:
        p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-x', '--no-header', '-p', 'no:cacheprovider', *tests],
                           cwd=ROOT, env=env, capture_output=True, timeout=90)
        return {0: 'выжил', 1: 'убит'}.get(p.returncode, 'ошибка прогона')
    except subprocess.TimeoutExpired:
        return 'ошибка прогона'


def run_tests(tests):
    return run_status(tests) == 'убит'


def main(paths, limit, seed=1, budget=None):
    rows = []
    t0 = time.time()
    for path in paths:
        path = os.path.abspath(path)
        orig = open(path, encoding='utf-8').read()
        tests = tests_for(path)
        n_sites = len(sites(ast.parse(orig)))
        idxs = list(range(n_sites))
        random.Random(seed).shuffle(idxs)
        if os.environ.get('SITES'):      # явный список мест по порядку обхода дерева: 81,96,180-273 (без перемешивания)
            idxs = []
            for part in os.environ['SITES'].split(','):
                a, _, b = part.partition('-')
                idxs += list(range(int(a), int(b or a) + 1))
            idxs = sorted(i for i in set(idxs) if i < n_sites)
        else:
            idxs = sorted(idxs[int(os.environ.get('OFFSET', '0')):][:limit])
        if not tests:
            rows += [(os.path.relpath(path, ROOT), i, '', 0, 'нет тестов', 'выжил') for i in idxs]
            continue
        base = run_status(tests)
        if base != 'выжил':
            raise SystemExit(f'{path}: тесты модуля без порчи не зелёные ({base}): прогон остановлен (нет пакета из requirements.txt?)')
        try:
            for i in idxs:
                if budget and time.time() - t0 > budget:
                    break
                new, kind, line, desc = apply(orig, i)
                open(path, 'w', encoding='utf-8').write(new)
                rows.append((os.path.relpath(path, ROOT), i, kind, line, desc, run_status(tests)))
        finally:
            open(path, 'w', encoding='utf-8').write(orig)
        print(path, len(tests), 'тестов', n_sites, 'мест', flush=True)
    return rows


if __name__ == '__main__':
    lim = int(os.environ.get('LIMIT', '30'))
    rows = main(sys.argv[1:], lim, budget=int(os.environ.get('BUDGET', '0')) or None)
    out = os.environ.get('OUT') or os.path.join(ROOT, 'data', 'results', 'v3_mutants.csv')
    new = not os.path.exists(out)
    with open(out, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new:
            w.writerow(['модуль', 'место', 'вид', 'строка', 'порча', 'итог', 'прогон'])
        prog = os.environ.get('PROGON', 'до')
        w.writerows([list(r) + [prog] for r in rows])
    for m in sorted({r[0] for r in rows}):
        rr = [r for r in rows if r[0] == m]
        print(m, len(rr), 'выжило', sum(r[5] == 'выжил' for r in rr))
