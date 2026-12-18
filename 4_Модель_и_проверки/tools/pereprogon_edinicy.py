"""Список единиц перепрогона по слоям (docs/v4/metodika_predlozheniya_2026-12-10.md, раздел 8.2) и делёжка.

Слои (единица попадает в один слой, первый по порядку):
- А0: действующая находка публикации 1: блоки «## Н...» docs/nahodki.md, docs/v2/nahodki.md, docs/v3/nahodki.md (правило «Две
  публикации» PLAN4.md: этап 12, docs/v4/nahodki.md, не входит), кроме снятых (nk/analysis/nahodki_status.py::is_snyata);
  так же считают tools/make_karta.py::load_findings и nk/analysis/konst_srez.py (496).
- А1: функция ядра (nk/ без nk/analysis, nk/applied, nk/population; функции верхнего уровня и методы классов), которая
  (а) достижима по вызовам от генераторов отчётов: nk/run.py, nk/run2.py (путь нагрузки) и модулей-генераторов из
  docs/v3/reproduce_map.csv и nk/analysis/polnaya_nagruzka_otchet.py (граф tools/razvilki_na_puti.py::graph: имя вызова
  сопоставляется со всеми функциями с таким именем, верхняя оценка); или (б) названа в тексте действующей находки
  («nk/x/y.py::f», «nk/x/y.py f», «nk.x.y.f»); или (в) имеет устаревший вердикт (tools/verdikt_svezhest.py::check).
- А2: отчёт с числами: reports/*.md, reports/v3/*.md, publikaciya1/red3/statya_red3.md.
- Б: остальные функции ядра.

Столбцы docs/v5/pereprogon/edinicy.csv: слой; единица; исполнитель; аудитор; выборка Б (1, если карточка слоя Б идёт
в выборку аудита 1 из 5); основание (для А1: путь/находка/устаревший); нормы из докстринга; нормы из реестров покрытия (с
файлом и строкой); реестр находки (файл:строка заголовка); сертификат; файл единицы.
Исполнитель = sha1(единица)[0:8] mod N + 1, аудитор = sha1(единица)[8:16] mod M + 1: от PYTHONHASHSEED не зависит.

Запуск: python3 tools/pereprogon_edinicy.py [--ispolniteley 8] [--auditorov 4] [--ne-pisat]
        python3 tools/pereprogon_edinicy.py --pervaya-pachka 10 --ispolnitel 3
            печатает первые 10 единиц исполнителя 3 по docs/v5/pereprogon/edinicy.csv (порядок правил: слои А0, А1, А2, Б); если
            задана переменная окружения PEREPROGON_PODSADNYE (список подсадных вне репозитория), все подсадные единицы исполнителя
            входят в пачку, без пометки, какие именно (порядок внутри пачки по хешу единицы). Файл не пишет.
"""
import argparse
import collections
import csv
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pereprogon_lib import (ROOT, PP, core_functions, findings, certificates, registry_index, function_norms,  # noqa: E402
                            ispolnitel, auditor, v_vyborke_b, unit_filename, EXCLUDE)

COLS = ["слой", "единица", "исполнитель", "аудитор", "выборка Б", "основание", "нормы из докстринга",
        "нормы из реестров", "реестр находки", "сертификат", "файл"]


def generator_entries():
    ent = {"nk/run.py", "nk/run2.py", "nk/analysis/polnaya_nagruzka_otchet.py"}
    p = ROOT / "docs/v3/reproduce_map.csv"
    if p.exists():
        for r in csv.DictReader(open(p, encoding="utf-8")):
            m = (r.get("модуль") or "").strip()
            if m.startswith("nk/") and m.endswith(".py"):
                ent.add(m)
    return ent


def reachable(entries):
    import razvilki_na_puti as rp
    funcs, byname, calls = rp.graph()
    seen = {k for k in funcs if k[0] in entries}
    stack = list(seen)
    while stack:
        k = stack.pop()
        for nm, *_ in calls.get(k, []):
            for k2 in byname.get(nm, []):
                if k2 not in seen:
                    seen.add(k2)
                    stack.append(k2)
    return {f"{a}::{b}" for a, b in seen}


def named_in_findings(fnd, funcs):
    tops = collections.defaultdict(set)
    for uid in funcs:
        rel, name = uid.split("::", 1)
        tops[rel].add(name.split(".")[0])
    out = collections.defaultdict(set)
    for num, _, _, text in fnd:
        for m in re.finditer(r"(nk/[\w/]+\.py)(?:::|\s+|`\s*|\s*\()`?([A-Za-z_]\w*)", text):
            uid = f"{m.group(1)}::{m.group(2)}"
            if uid in funcs:
                out[uid].add(num)
        for m in re.finditer(r"\bnk((?:\.\w+)+)", text):
            parts = m.group(1).strip(".").split(".")
            for i in range(len(parts) - 1, 0, -1):
                rel = "nk/" + "/".join(parts[:i]) + ".py"
                if rel in tops:
                    uid = f"{rel}::{parts[i]}"
                    if uid in funcs:
                        out[uid].add(num)
                    break
    return out


def stale(funcs):
    import verdikt_svezhest as vs
    res = set()
    st, _, _ = vs.check()
    for _, _, _, changed in st:
        for c in changed:
            uid = c.split(" (")[0]
            if uid in funcs:
                res.add(uid)
    return res


def reports():
    out = sorted(p.relative_to(ROOT).as_posix() for p in list((ROOT / "reports").glob("*.md")) + list((ROOT / "reports/v3").glob("*.md")))
    art = "publikaciya1/red3/statya_red3.md"
    if (ROOT / art).exists():
        out.append(art)
    return out


def build(n=8, m=4):
    funcs = core_functions()
    fnd = findings()
    certs = certificates()
    reg = registry_index()
    path_load = reachable({"nk/run.py", "nk/run2.py"}) & set(funcs)
    path_gen = reachable(generator_entries()) & set(funcs)
    named = named_in_findings(fnd, funcs)
    old = stale(funcs)
    rows, stat = [], {}
    for num, regfile, line, _ in fnd:
        rows.append(dict(слой="А0", единица=num, основание="действующая находка", **{"реестр находки": f"{regfile}:{line}",
                         "сертификат": certs.get(num, "")}))
    a1 = set(path_gen) | set(named) | old
    stat.update(path_load=len(path_load), path_gen=len(path_gen), named=len(named), stale=len(old),
                narrow=len(path_load | set(named) | old), a1=len(a1), funcs=len(funcs))
    for uid in sorted(funcs):
        rel, node = funcs[uid]
        doc, regn = function_norms(uid, node, reg)
        why = []
        if uid in path_load:
            why.append("путь нагрузки")
        elif uid in path_gen:
            why.append("путь генератора")
        if uid in named:
            why.append("находки " + " ".join(sorted(named[uid])))
        if uid in old:
            why.append("устаревший вердикт")
        rows.append(dict(слой="А1" if uid in a1 else "Б", единица=uid, основание="; ".join(why),
                         **{"нормы из докстринга": "; ".join(doc), "нормы из реестров": "; ".join(regn)}))
    for r in reports():
        rows.append(dict(слой="А2", единица=r, основание="отчёт"))
    order = {"А0": 0, "А1": 1, "А2": 2, "Б": 3}
    rows.sort(key=lambda r: (order[r["слой"]], r["единица"]))
    for r in rows:
        r["исполнитель"] = ispolnitel(r["единица"], n)
        r["аудитор"] = auditor(r["единица"], m)
        r["выборка Б"] = int(v_vyborke_b(r["единица"])) if r["слой"] == "Б" else ""
        r["файл"] = f"docs/v5/pereprogon/{r['исполнитель']}/{unit_filename(r['единица'])}"
    return rows, stat


def to_csv(rows) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in COLS})
    return buf.getvalue()


ORDER_B = ("nk/subsoil/", "nk/excise/", "nk/prefs/", "nk/eaeu/", "nk/kpn2/", "nk/admin/")


def poryadok(rows):
    """Порядок единиц исполнителя по правилам (PRAVILA_ISPOLNITELYA.md, 1.2)."""
    sl = {"А0": 0, "А1": 1, "А2": 2, "Б": 3}

    def key(ir):
        i, r = ir
        b = next((k for k, pre in enumerate(ORDER_B) if r["единица"].startswith(pre)), len(ORDER_B)) if r["слой"] == "Б" else 0
        return (sl.get(r["слой"], 9), b, i)
    return [r for _, r in sorted(enumerate(rows), key=key)]


def pervaya_pachka(n, isp, podsadnye=()):
    """Первые n единиц исполнителя isp; подсадные единицы исполнителя (из списка podsadnye) входят все, остальное добирается
    по порядку правил; внутри пачки порядок по хешу (подсадные не выделяются)."""
    import hashlib
    rows = [r for r in csv.DictReader(open(PP / "edinicy.csv", encoding="utf-8")) if r["исполнитель"] == str(isp)]
    pods = {u for u in podsadnye}
    mine = [r for r in rows if r["единица"] in pods]
    rest = [r for r in poryadok(rows) if r["единица"] not in pods]
    batch = mine + rest[:max(n - len(mine), 0)]
    return sorted(batch, key=lambda r: hashlib.sha1(("pachka" + r["единица"]).encode("utf-8")).hexdigest())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pervaya-pachka", type=int, help="напечатать первые N единиц исполнителя (--ispolnitel)")
    ap.add_argument("--ispolnitel", type=int)
    ap.add_argument("--ispolniteley", type=int, default=8)
    ap.add_argument("--auditorov", type=int, default=4)
    ap.add_argument("--ne-pisat", action="store_true", help="только печать счёта, файл не писать")
    a = ap.parse_args()
    if a.pervaya_pachka:
        import os
        if not a.ispolnitel:
            raise SystemExit("нужен --ispolnitel N")
        pods = []
        pp = os.environ.get("PEREPROGON_PODSADNYE", "").strip()
        if pp and Path(pp).exists():
            pods = [r["единица"].strip() for r in csv.DictReader(open(pp, encoding="utf-8"))]
        for r in pervaya_pachka(a.pervaya_pachka, a.ispolnitel, pods):
            print(r["слой"], r["единица"], r["файл"])
        return
    rows, st = build(a.ispolniteley, a.auditorov)
    if not a.ne_pisat:
        PP.mkdir(parents=True, exist_ok=True)
        (PP / "edinicy.csv").write_text(to_csv(rows), encoding="utf-8")
    cnt = collections.Counter(r["слой"] for r in rows)
    print("единиц по слоям:", ", ".join(f"{k} {cnt[k]}" for k in ("А0", "А1", "А2", "Б")), f"(всего {len(rows)})")
    print(f"функций ядра (без {', '.join(EXCLUDE)}; верхний уровень и методы): {st['funcs']}")
    print(f"А1: путь нагрузки (nk/run.py, nk/run2.py) {st['path_load']}, путь всех генераторов {st['path_gen']}, "
          f"названы в находках {st['named']}, устаревший вердикт {st['stale']}; узко (нагрузка+находки+устаревшие) {st['narrow']}, "
          f"А1 всего {st['a1']}")
    print("по исполнителям:")
    for i in range(1, a.ispolniteley + 1):
        c = collections.Counter(r["слой"] for r in rows if r["исполнитель"] == i)
        print(f"  {i}: " + ", ".join(f"{k} {c[k]}" for k in ("А0", "А1", "А2", "Б")))
    print("по аудиторам:")
    for i in range(1, a.auditorov + 1):
        c = collections.Counter(r["слой"] for r in rows if r["аудитор"] == i)
        nb = sum(1 for r in rows if r["аудитор"] == i and r["выборка Б"] == 1)
        print(f"  {i}: " + ", ".join(f"{k} {c[k]}" for k in ("А0", "А1", "А2")) + f", Б в выборке {nb} из {c['Б']}")


if __name__ == "__main__":
    main()
