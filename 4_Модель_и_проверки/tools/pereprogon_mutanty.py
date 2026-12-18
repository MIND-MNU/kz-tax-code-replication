"""Мутанты функции ядра как приёмка карточки перепрогона (версия 2, изменение 1).

Для функции единицы строятся мутанты исходного кода через ast, в памяти (файл nk/ на диске не меняется):
  - сравнения: > на >=, >= на >, < на <=, <= на <, == на !=, != на ==;
  - max на min и min на max;
  - ветвь if (и условного выражения «a if x else b»): условие заменяется на True и на False;
  - числовая константа: целая +1, дробная x1.1 (ноль: 1.0); второй аргумент round() не трогается;
  - and на or и or на and.
Строки карточки с итогом «совпало» или «развилка» прогоняются на каждом мутанте: каждый вызов («выполнено», «не выполнено»),
который на исходной функции дал ожидаемое, должен дать его и на мутанте. Мутант убит, если хотя бы один такой вызов дал другое
значение, упал или не уложился в 2 секунды. Мутант, который не компилируется или падает при создании, не считается.
Не больше 200 мутантов на функцию (выборка детерминированная: равномерно по списку). Функция без сравнений, ветвлений и чисел:
0 мутантов, проверка пропускается с пометкой.

Карточка принимается, если убито не меньше 80 % мутантов (без оправданных). Выживший мутант оправдывается строкой шапки
  # мутант выжил: <номер мутанта, как напечатан>: <почему он равнозначен исходному коду>
например «# мутант выжил: 152:31 < на <=: при цене, равной минимуму, разница 0, налог 0 при обоих знаках».

Запуск: python3 tools/pereprogon_mutanty.py <файл карточки>   (печатает долю убитых и выживших)
"""
import ast
import copy
import importlib
import inspect
import re
import signal
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MAX_MUTANTS = 200
POROG = 0.8
TIMEOUT = 2.0
CMP_SWAP = {ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
CMP_SIGN = {ast.Gt: ">", ast.GtE: ">=", ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!="}


class _Timeout(Exception):
    pass


def _skip_consts(fn):
    """id узлов, которые не мутируются: сигнатура (умолчания, аннотации), декораторы, docstring, второй аргумент round()."""
    skip = set()
    for part in [fn.args, fn.returns] + list(fn.decorator_list):
        if part is not None:
            skip.update(id(x) for x in ast.walk(part))
    body = fn.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        skip.add(id(body[0].value))
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "round" and len(n.args) > 1:
            skip.add(id(n.args[1]))
    return skip


def kandidaty(fn):
    """[(номер узла в ast.walk, вид, описание, строка, столбец)] для функции fn (узел FunctionDef)."""
    out = []
    skip = _skip_consts(fn)
    for i, n in enumerate(ast.walk(fn)):
        if id(n) in skip:
            continue
        ln, col = getattr(n, "lineno", 0), getattr(n, "col_offset", 0)
        if isinstance(n, ast.Compare):
            for j, op in enumerate(n.ops):
                if type(op) in CMP_SWAP:
                    a, b = CMP_SIGN[type(op)], CMP_SIGN[CMP_SWAP[type(op)]]
                    out.append((i, ("cmp", j), f"{a} на {b}", ln, col))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("max", "min"):
            out.append((i, ("maxmin",), f"{n.func.id} на {'min' if n.func.id == 'max' else 'max'}", ln, col))
        elif isinstance(n, (ast.If, ast.IfExp)):
            out.append((i, ("if", True), "условие ветви на True", ln, col))
            out.append((i, ("if", False), "условие ветви на False", ln, col))
        elif isinstance(n, ast.BoolOp):
            a = "and" if isinstance(n.op, ast.And) else "or"
            out.append((i, ("bool",), f"{a} на {'or' if a == 'and' else 'and'}", ln, col))
        elif isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            v = n.value
            nv = v + 1 if isinstance(v, int) else (v * 1.1 if v else 1.0)
            out.append((i, ("const", nv), f"константа {v!r} на {nv!r}", ln, col))
    if len(out) > MAX_MUTANTS:
        step = len(out) / MAX_MUTANTS
        out = [out[int(k * step)] for k in range(MAX_MUTANTS)]
    return out


def primenit(fn, kand):
    """Копия fn с одной заменой."""
    new = copy.deepcopy(fn)
    idx, kind = kand[0], kand[1]
    node = list(ast.walk(new))[idx]
    if kind[0] == "cmp":
        node.ops[kind[1]] = CMP_SWAP[type(node.ops[kind[1]])]()
    elif kind[0] == "maxmin":
        node.func.id = "min" if node.func.id == "max" else "max"
    elif kind[0] == "if":
        node.test = ast.copy_location(ast.Constant(kind[1]), node.test)
    elif kind[0] == "bool":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif kind[0] == "const":
        node.value = kind[1]
    return new


def _uzel(uid):
    """(модуль, файл, класс или None, узел функции) по «nk/x.py::f» или «nk/x.py::Класс.метод»."""
    import pereprogon_lib as L
    rel, name = uid.split("::", 1)
    mod = importlib.import_module(rel[:-3].replace("/", "."))
    tree = ast.parse((L.ROOT / rel).read_text(encoding="utf-8"))
    parts = name.split(".")
    body, cls = tree.body, None
    if len(parts) == 2:
        cls = next(n for n in body if isinstance(n, ast.ClassDef) and n.name == parts[0])
        body = cls.body
    fn = next(n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == parts[-1])
    return mod, str(L.ROOT / rel), cls, fn


def sobrat(mod, filename, cls, fn_new):
    """Объект функции из изменённого узла: исполняется в копии пространства имён модуля."""
    g = dict(mod.__dict__)
    if cls is None:
        tree = ast.Module(body=[fn_new], type_ignores=[])
    else:
        g["_Iskhodnyi_klass_"] = getattr(mod, cls.name)
        tree = ast.Module(body=[ast.ClassDef(name=cls.name, bases=[ast.Name("_Iskhodnyi_klass_", ast.Load())], keywords=[],
                                             body=[fn_new], decorator_list=[], type_params=[])], type_ignores=[])
    ast.fix_missing_locations(tree)
    exec(compile(tree, filename, "exec"), g)
    return g[fn_new.name] if cls is None else getattr(g[cls.name], fn_new.name)


def _s_taimautom(fn, sec):
    if threading.current_thread() is not threading.main_thread():
        return fn()

    def h(*_):
        raise _Timeout()
    old = signal.signal(signal.SIGALRM, h)
    signal.setitimer(signal.ITIMER_REAL, sec)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def pary(uid, rows):
    """Вызовы карточки, годные для мутантов: [(текст вызова, код, ожидаемое)] из строк «совпало» и «развилка», где вызов
    на исходной функции дал ожидаемое."""
    import pereprogon_lib as L
    out = []
    for r in rows:
        itog = (r.get("итог") or "").strip()
        if not (itog == "совпало" or itog == "развилка"):
            continue
        for c, e in (("вызов выполнено", "ожидаемое выполнено"), ("вызов не выполнено", "ожидаемое не выполнено")):
            expr = (r.get(c) or "").strip()
            try:
                exp = L.parse_expected(r.get(e) or "", uid)
                res = L.run_call_exp(expr, uid, exp)
            except Exception:
                continue
            if L.same(res, exp):
                out.append((expr, compile(expr, "<вызов>", "eval"), exp))
    return out


def opravdany(head):
    """{номер мутанта: причина} из строк шапки «# мутант выжил: <номер>: <почему>»."""
    out = {}
    for v in head.get("мутант выжил", []):
        m = re.match(r"^(\d+:\d+ .+? на .+?):\s*(\S.*)$", v)
        if m:
            out[m.group(1).strip()] = m.group(2).strip()
    return out


def prigon(uid, rows, head=None):
    """Итог проверки мутантами: dict(vsego, ubito, opravdano, vyzhili [(номер, описание)], dolya, propusk, sekund)."""
    import pereprogon_lib as L
    t0 = time.time()
    res = dict(vsego=0, ubito=0, opravdano=0, vyzhili=[], dolya=1.0, propusk="", sekund=0.0, slomany=0)
    try:
        mod, filename, cls, fn = _uzel(uid)
    except Exception as e:
        res["propusk"] = f"исходный код функции не найден ({e})"
        return res
    kand = kandidaty(fn)
    if not kand:
        res["propusk"] = "0 мутантов: в функции нет сравнений, ветвлений, max/min, and/or и чисел"
        return res
    pp = pary(uid, rows)
    src = Path(filename).read_text(encoding="utf-8").splitlines()
    oprav = opravdany(head or {})
    base_ns = L.namespace(uid)
    for k in kand:
        idx, kind, desc, ln, col = k
        num = f"{ln}:{col} {desc}"
        try:
            fm = sobrat(mod, filename, cls, primenit(fn, k))
        except Exception:
            res["slomany"] += 1
            continue
        res["vsego"] += 1
        ns = dict(base_ns, f=fm)
        killed = False
        for expr, code, exp in pp:
            try:
                got = _s_taimautom(lambda: eval(code, ns), TIMEOUT)
            except BaseException as e:   # noqa: B036 (тайм-аут и любое падение: мутант убит, кроме ожидаемого исключения)
                if isinstance(e, KeyboardInterrupt):
                    raise
                if isinstance(exp, L.Isklyuchenie) and any(c.__name__ == exp.name for c in type(e).__mro__):
                    continue
                killed = True
                break
            if not L.same(got, exp):
                killed = True
                break
        if killed:
            res["ubito"] += 1
        elif num in oprav:
            res["opravdano"] += 1
        else:
            code_line = src[ln - 1].strip() if 0 < ln <= len(src) else ""
            res["vyzhili"].append((num, f"{uid.split('::')[0]}:{ln} «{code_line[:120]}»"))
    den = res["vsego"] - res["opravdano"]
    res["dolya"] = res["ubito"] / den if den else 1.0
    res["sekund"] = round(time.time() - t0, 2)
    return res


def main():
    import pereprogon_lib as L
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    head, rows, _ = L.read_unit_file(Path(sys.argv[1]))
    uid = (head.get("единица") or [""])[0]
    r = prigon(uid, rows, head)
    if r["propusk"]:
        print("пропуск:", r["propusk"])
        return
    print(f"{uid}: мутантов {r['vsego']}, убито {r['ubito']}, оправдано {r['opravdano']}, выжили {len(r['vyzhili'])}, "
          f"доля убитых {r['dolya']:.0%} (порог {POROG:.0%}), {r['sekund']} с")
    for num, where in r["vyzhili"]:
        print(f"  выжил мутант {num}: {where}")


if __name__ == "__main__":
    main()
