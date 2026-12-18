"""Дописать в вызовы yavno(nk...., ...) файлов перепрогона параметры с умолчанием, появившиеся после правок ядра.

Запуск из корня клона: python3 tools/pereprogon_yavno_dopisat.py [--zapisat] [--prefix docs/v5/pereprogon]
Без --zapisat только отчёт. Значение дописывается как repr(умолчание): число вызова при этом не меняется по построению.
Печатает: сколько файлов и вызовов изменено; вызовы, которые дописать нельзя (умолчание не литерал, функция не найдена).
"""
import ast
import csv
import io
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import pereprogon_lib as L  # noqa: E402
import pereprogon_yavno as Y  # noqa: E402


def literal(v):
    r = repr(v)
    try:
        return r if ast.literal_eval(r) == v or v != v else None
    except Exception:
        return None


def dopisat(expr: str, problems: list):
    """Вернуть (новое выражение, число дописанных параметров)."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        return expr, 0
    b = expr.encode("utf-8")
    lines = expr.split("\n")
    if len(lines) > 1:
        return expr, 0
    ins = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "yavno" and n.args):
            continue
        name = ast.unparse(n.args[0])
        if not name.startswith("nk."):
            continue
        try:
            func = eval(compile(name, "<f>", "eval"), L.namespace(None))
        except Exception as e:
            problems.append(f"не найдена {name}: {type(e).__name__}")
            continue
        if any(isinstance(a, ast.Starred) for a in n.args) or any(k.arg is None for k in n.keywords):
            problems.append(f"звёздочка в вызове {name}")
            continue
        try:
            miss = Y.ne_peredany(func, n.args[1:], {k.arg: None for k in n.keywords})
            target = func.__init__ if isinstance(func, type) else func
            import inspect
            sig = inspect.signature(target)
        except Exception as e:
            problems.append(f"подпись {name}: {type(e).__name__}: {e}")
            continue
        add = []
        for m in miss:
            lit = literal(sig.parameters[m].default)
            if lit is None:
                problems.append(f"{name}: умолчание {m} не литерал: {sig.parameters[m].default!r}")
                add = None
                break
            add.append(f"{m}={lit}")
        if add:
            ins.append((n.end_col_offset - 1, ", " + ", ".join(add), len(add)))
    if not ins:
        return expr, 0
    total = 0
    for pos, text, k in sorted(ins, reverse=True):
        if b[pos:pos + 1] != b")":
            problems.append(f"позиция скобки не сошлась: {expr[:80]}")
            return expr, 0
        # запятая перед скобкой, если она уже стоит
        j = pos - 1
        while j >= 0 and b[j:j + 1] in (b" ",):
            j -= 1
        t = text[2:] + ", " if b[j:j + 1] == b"," else text
        if b[j:j + 1] == b",":
            b = b[:j + 1] + b" " + text[2:].encode("utf-8") + b[pos:]
        else:
            b = b[:pos] + t.encode("utf-8") + b[pos:]
        total += k
    new = b.decode("utf-8")
    ast.parse(new, mode="eval")
    return new, total


def row_text(cells):
    s = io.StringIO()
    csv.writer(s, lineterminator="").writerow(cells)
    return s.getvalue()


def main():
    zapisat = "--zapisat" in sys.argv
    prefix = "docs/v5/pereprogon"
    if "--prefix" in sys.argv:
        prefix = sys.argv[sys.argv.index("--prefix") + 1]
    files = sorted(p for p in (ROOT / prefix).rglob("*.csv"))
    nf = nc = 0
    skipped = []
    allprob = {}
    for p in files:
        text = p.read_text(encoding="utf-8")
        if "yavno(" not in text:
            continue
        out = []
        changed = 0
        problems = []
        for line in text.split("\n"):
            if "yavno(" not in line or line.startswith("#"):
                out.append(line)
                continue
            try:
                cells = next(csv.reader([line]))
            except Exception:
                out.append(line)
                problems.append("строка не читается как csv")
                continue
            if row_text(cells) != line:
                # строка не воспроизводится записью csv (многострочная ячейка или иное оформление): правим подстановкой
                new_line = line
                for c in cells:
                    if "yavno(" in c:
                        nc_, k = dopisat(c, problems)
                        if k:
                            a, bq = c.replace('"', '""'), nc_.replace('"', '""')
                            if new_line.count(a) >= 1:
                                new_line = new_line.replace(a, bq)
                                changed += k
                            else:
                                problems.append("ячейка не найдена подстановкой")
                out.append(new_line)
                continue
            k_row = 0
            for i, c in enumerate(cells):
                if "yavno(" in c:
                    cells[i], k = dopisat(c, problems)
                    k_row += k
            if k_row:
                out.append(row_text(cells))
                changed += k_row
            else:
                out.append(line)
        if problems:
            allprob[str(p.relative_to(ROOT))] = sorted(set(problems))
        if changed:
            nf += 1
            nc += changed
            if zapisat:
                p.write_text("\n".join(out), encoding="utf-8")
    print(f"файлов с дописанными параметрами: {nf}; параметров дописано: {nc}; записано: {zapisat}")
    print(f"файлов с проблемами: {len(allprob)}")
    for f, pr in list(allprob.items())[:60]:
        print(" ", f)
        for x in pr[:6]:
            print("     ", x)


if __name__ == "__main__":
    main()
