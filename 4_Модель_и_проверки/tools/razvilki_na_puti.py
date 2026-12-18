"""Развилки на пути расчёта нагрузки популяции: какие переключатели прочтений лежат на пути nk/run.py и nk/run2.py,
какие из них расчёт ни разу не меняет (число получено только при значении по умолчанию) и названа ли развилка в отчёте.

Метод (статический, по AST, без запуска расчёта): от функций nk/run.py и nk/run2.py идём по вызовам; имя вызываемой функции
сопоставляется со всеми функциями ядра с таким именем (верхняя оценка пути). Переключатели берутся из
data/results/v3_switch.csv, номера развилок из data/results/v3_razvilki_tablica.csv. Переключатель «меняется», если хотя бы
один вызывающий на пути передаёт его именованным или позиционным аргументом.

С ключом --vliyanie дополнительно: значение по умолчанию подменяется вторым прочтением, расчёт run() и run2() пишется во
временную папку, печатается изменение суммы нагрузки домохозяйств и субъектов в тенге. В репозиторий ничего не пишется.

Запуск: python3 tools/razvilki_na_puti.py [--vliyanie]
"""
import ast
import collections
import csv
import glob
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = ('nk/run.py', 'nk/run2.py')
REPORT = 'reports/polnaya_nagruzka.md'


def graph():
    funcs, byname, calls = {}, collections.defaultdict(list), {}
    for f in sorted(glob.glob(str(ROOT / 'nk' / '**' / '*.py'), recursive=True)):
        rel = Path(f).relative_to(ROOT).as_posix()
        try:
            tree = ast.parse(Path(f).read_text(encoding='utf-8'))
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef):
                k = (rel, n.name)
                funcs[k] = n
                byname[n.name].append(k)
                cs = []
                for c in ast.walk(n):
                    if isinstance(c, ast.Call):
                        nm = c.func.id if isinstance(c.func, ast.Name) else (c.func.attr if isinstance(c.func, ast.Attribute) else None)
                        if nm:
                            cs.append((nm, {kw.arg for kw in c.keywords if kw.arg}, any(kw.arg is None for kw in c.keywords), len(c.args)))
                calls[k] = cs
    return funcs, byname, calls


def on_path():
    """Список (файл, функция, переключатель, меняется ли, [номера развилок]) для переключателей на пути расчёта."""
    funcs, byname, calls = graph()
    seen = {k for k in funcs if k[0] in ENTRY}
    stack = list(seen)
    passed, star, npos = collections.defaultdict(set), collections.defaultdict(bool), collections.defaultdict(int)
    while stack:
        k = stack.pop()
        for nm, kws, st, n in calls.get(k, []):
            for k2 in byname.get(nm, []):
                passed[k2] |= kws
                star[k2] |= st
                npos[k2] = max(npos[k2], n)
                if k2 not in seen:
                    seen.add(k2)
                    stack.append(k2)
    rid = collections.defaultdict(list)
    with open(ROOT / 'data/results/v3_razvilki_tablica.csv', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            for m in re.finditer(r'(nk/[\w/]+\.py)::(\w+)\((\w+)\)', r['функции']):
                rid[m.groups()].append(r['развилка'])
    out = []
    with open(ROOT / 'data/results/v3_switch.csv', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            k = (r['модуль'], r['функция'])
            if k not in seen or r['функция'].endswith('_3vl'):
                continue
            a = funcs[k].args
            names = [x.arg for x in a.args] + [x.arg for x in a.kwonlyargs]
            p = r['переключатель']
            pos = names.index(p) if p in names else 10 ** 6
            varied = p in passed[k] or star[k] or npos[k] > pos
            out.append((k[0], k[1], p, varied, rid.get((k[0], k[1], p), [])))
    return sorted(out), len(seen), len(funcs)


def not_named(report: str = REPORT):
    """Переключатели на пути, которые расчёт не меняет и развилка которых не названа в отчёте (или номер развилки не найден)."""
    text = (ROOT / report).read_text(encoding='utf-8')
    res = []
    for f, fn, p, varied, rids in on_path()[0]:
        if varied:
            continue
        if not rids or not any(re.search(re.escape(r) + r'(?![\d.])', text) for r in rids):
            res.append((f, fn, p, rids))
    return res


def vliyanie(rows):
    import importlib
    import inspect
    import tempfile
    import warnings
    import pandas as pd
    sys.path.insert(0, str(ROOT))
    warnings.filterwarnings('ignore')
    import nk.run as r1
    import nk.run2 as r2

    def total(out):
        r1.run(out=out)
        r2.run2(out=out)
        res = []
        for name in ('households_burden_all.csv', 'subjects_burden_all.csv'):
            d = pd.read_csv(out / name)
            res.append(float(d['total_all'].sum()))
        return res

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        base = total(out)
        for f, fn, p, varied, rids in rows:
            if varied:
                continue
            func = getattr(importlib.import_module(f[:-3].replace('/', '.')), fn)
            sig = inspect.signature(func)
            d = sig.parameters[p].default
            src = inspect.getsource(func)
            alts = set(re.findall(p + r"\s*(?:==|!=)\s*'([^']+)'", src))
            for g in re.findall(p + r"\s+(?:not\s+)?in\s+\(([^)]*)\)", src):
                alts |= set(re.findall(r"'([^']+)'", g))
            if isinstance(d, bool):
                alts = {not d}
            elif not alts and d in ('A', 'B'):
                alts = {'B' if d == 'A' else 'A'}
            for a in sorted(x for x in alts if x != d):
                pos_names = [n for n, q in sig.parameters.items()
                             if q.default is not inspect.Parameter.empty and q.kind != inspect.Parameter.KEYWORD_ONLY]
                old_d, old_k = func.__defaults__, dict(func.__kwdefaults__ or {})
                try:
                    if p in old_k:
                        func.__kwdefaults__[p] = a
                    else:
                        dl = list(func.__defaults__)
                        dl[pos_names.index(p)] = a
                        func.__defaults__ = tuple(dl)
                    cur = total(out)
                    print(f'{f}::{fn}({p}: {d!r} -> {a!r}) {",".join(rids) or "номер развилки не найден"}: '
                          f'домохозяйства {cur[0] - base[0]:+,.0f} тг, субъекты {cur[1] - base[1]:+,.0f} тг')
                except Exception as e:  # второе прочтение требует входа, которого расчёт не передаёт
                    print(f'{f}::{fn}({p}: {d!r} -> {a!r}): расчёт не идёт ({type(e).__name__})')
                finally:
                    func.__defaults__ = old_d
                    if func.__kwdefaults__ is not None:
                        func.__kwdefaults__.update(old_k)


if __name__ == '__main__':
    rows, n_seen, n_all = on_path()
    print(f'функций ядра {n_all}, на пути расчёта {ENTRY} (верхняя оценка): {n_seen}')
    print(f'переключателей на пути: {len(rows)}, расчёт не меняет: {sum(1 for r in rows if not r[3])}')
    for f, fn, p, varied, rids in rows:
        print(f'  {f}::{fn}({p}) | {"меняется" if varied else "только умолчание"} | {",".join(rids) or "-"}')
    bad = not_named()
    print(f'не меняется и не названо в {REPORT}: {len(bad)}')
    if '--vliyanie' in sys.argv:
        vliyanie(rows)
