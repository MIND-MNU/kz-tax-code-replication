"""Карточка условий функции (О-1, раздел 8.3 docs/v4/metodika_predlozheniya_2026-12-10.md): заготовка и проверка.

  python3 tools/pereprogon_kartochka.py --novaya nk/kpn/deduct_general.py::general_deduction
      создаёт docs/v5/pereprogon/<исполнитель>/nk.kpn.deduct_general__general_deduction.csv (исполнитель по
      docs/v5/pereprogon/edinicy.csv; --papka obrazec кладёт в другую папку). В заготовке: шапка (единица, исполнитель,
      сигнатура, нормы из докстринга и реестров, строки «прочитано» с номерами строк sources: вводная часть пункта, все части
      пункта, последняя часть статьи; предпроверка слов-маркеров по-русски и по-казахски) и по одной пустой строке на норму.
      Файл уже есть: не перезаписывает.
  python3 tools/pereprogon_kartochka.py --proverit docs/v5/pereprogon/3
      проверяет все карточки и файлы находок папки (или один файл) теми же проверками, что tests/test_pereprogon_*.py.

Схема карточки: строки шапки «# ключ: значение», затем CSV со столбцами
норма, цитата, sources, вид условия, вызов выполнено, ожидаемое выполнено, вызов не выполнено, ожидаемое не выполнено, итог,
примечание. sources: «sources/nk/st_0258.txt:11» или «...:11-14». Вызов: выражение Python; доступны f (функция единицы),
nk (nk.kpn.deduct_general.general_deduction импортируется сам), yavno, date, Decimal, Fraction, math.
Итог: совпало | расхождение | не закодировано | развилка | на вызывающем: <кто> | без вызова: <причина> | служебная: <почему нормы нет>.
"""
import argparse
import ast
import csv
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pereprogon_lib as L  # noqa: E402


def ispolnitel_iz_spiska(uid):
    p = L.PP / "edinicy.csv"
    if p.exists():
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if r["единица"] == uid:
                return r["исполнитель"]
    return str(L.ispolnitel(uid, 8))


def zagotovka(uid, papka=None):
    funcs = L.core_functions()
    if uid not in funcs:
        raise SystemExit(f"нет функции ядра {uid} (формат: nk/<путь>.py::<функция> или ::Класс.метод)")
    rel, node = funcs[uid]
    doc, reg = L.function_norms(uid, node, L.registry_index())
    isp = papka or ispolnitel_iz_spiska(uid)
    path = L.PP / isp / L.unit_filename(uid)
    if path.exists():
        raise SystemExit(f"файл уже есть: {path.relative_to(L.ROOT)} (не перезаписываю)")
    try:
        sig = str(inspect.signature(L.resolve(uid)))
    except Exception as e:
        sig = f"не получена: {e}"
    head = [("единица", uid), ("исполнитель", isp), ("сигнатура", f"{uid.split('::')[1]}{sig}"),
            ("нормы из докстринга", "; ".join(doc) or "нет"), ("нормы из реестров", "; ".join(reg) or "нет")]
    norms = []
    for s in doc + [x.split(" (")[0] for x in reg]:
        t = L.norms_in_text(s)
        if t and t[0] not in norms:
            norms.append(t[0])
    punkty = []
    for t in norms:
        for p in L.rasshirit_punkty(t[2]) or [""]:
            key = (t[0], t[1], p)
            if key not in punkty:
                punkty.append(key)
    rows, all_m = [], 0
    for act, st, p in punkty:
        f, parts = L.punkt_lines(act, st, p)
        name = L.fmt_norm((act, st, p, ""))
        if not f:
            head.append(("прочитано", f"НЕ НАЙДЕН ФАЙЛ СТАТЬИ ({name}): найти вручную"))
            continue
        for what, a, b in parts:
            head.append(("прочитано", f"{f}:{a}" + (f"-{b}" if b != a else "") + f" ({name}: {what})"))
        ru = L.punkt_text(act, st, p)
        kk = L.kk_punkt_text(st, p) if act == "НК" else ""
        m = L.markery(ru, kk)
        all_m += sum(x[1] for x in m)
        head.append(("маркеры", f"{name}: " + ("; ".join(f"«{r}» {a} (каз «{k}» {b})" for r, a, k, b in m) or "нет")
                     + ("" if kk or act != "НК" else "; каз текст пункта не найден")))
        rows.append({"норма": name, "sources": f"{f}:{parts[0][1]}"})
    for f, why in L.stati_dlya_chteniya(norms):
        if why.startswith("отсылка"):
            n = L.posledniaya_stroka((L.ROOT / f).read_text(encoding="utf-8").splitlines())
            head.append(("отсылки", f"{f}:2-{n} ({why}): читать целиком, если строки карточки цитируют этот пункт (проверка требует)"))
    head.append(("маркеров всего", f"{all_m}: строк условий в карточке не меньше, или в примечании сказано, почему маркер не условие"))
    head.append(("срок действия", "если в норме или функции есть дата или год: прочитать НК ст. 828-848 (sources/nk/st_0828.txt ... st_0848.txt) и записать строкой «прочитано»"))
    if not rows:
        rows.append({"итог": "служебная: ", "примечание": "нормы в докстринге и реестрах не названы: написать, что делает функция"})
    L.write_unit_file(path, head, L.KARTOCHKA_COLS, rows)
    return path


def proverit(target):
    p = Path(target)
    files = sorted(p.glob("*.csv")) if p.is_dir() else [p]
    bad = 0
    for f in files:
        head, _, _ = L.read_unit_file(f)
        if not any(k in head for k in ("единица", "находка", "отчёт")):
            print("пропуск  " + str(f) + " (нет шапки «# единица», «# находка» или «# отчёт»: не файл единицы)")
            continue
        info = []
        errs = L.check_nahodka(f) if f.name.startswith(("Н", "reports__", "publikaciya1__")) else L.check_kartochka(f, info)
        print(("ОШИБКИ " if errs else "ок     ") + str(f))
        for e in errs:
            print("    " + e)
        for e in info:
            print("    (пометка) " + e)
        bad += bool(errs)
    print(f"файлов единиц {sum(1 for f in files if any(k in L.read_unit_file(f)[0] for k in ('единица', 'находка', 'отчёт')))}, с ошибками {bad}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--novaya")
    ap.add_argument("--papka", help="папка вместо номера исполнителя (например obrazec)")
    ap.add_argument("--proverit")
    a = ap.parse_args()
    if a.novaya:
        print(zagotovka(a.novaya, a.papka).relative_to(L.ROOT))
    elif a.proverit:
        sys.exit(1 if proverit(a.proverit) else 0)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
