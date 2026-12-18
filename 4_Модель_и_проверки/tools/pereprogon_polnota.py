"""Полнота перепрогона (раздел 8.5 docs/v4/metodika_predlozheniya_2026-12-10.md): по docs/v5/pereprogon/edinicy.csv на слой и
на исполнителя считает: есть файл единицы, файл проходит проверки тестов (tools/pereprogon_lib.py::check_kartochka или
check_nahodka), есть файл аудитора docs/v5/pereprogon/audit<N>/<тот же файл> (для слоя Б только у единиц выборки 1 из 5),
вердикт аудитора; итоги по видам. Печатает остаток. Скрипт для дирижёра и координатора; в репозиторий не пишет.

Контроль (только координатору; списки лежат ВНЕ репозитория, исполнителям не показывать):
  PEREPROGON_KONTROL=<путь к pereprogon_kontrol.csv>: контрольный набор (известные расхождения ядра и единицы, где они должны быть
  записаны); PEREPROGON_PODSADNYE=<путь к pereprogon_podsadnye.csv>: подсадные единицы (столбцы: единица, известный дефект,
  признак: регулярное выражение по тексту файла единицы, флаги MULTILINE и IGNORECASE). С ключом --kontrol печатает по каждому
  исполнителю: сколько подсадных в его сделанных единицах, сколько найдено, допуск (найдено не меньше двух третей). Без
  переменных окружения раздел контроля не печатается.

Схема файла аудитора (только шапка, CSV-части нет):
  # единица: <как в edinicy.csv>
  # аудитор: <N>
  # проверка 1 цитаты: да | нет: <что>
  # проверка 2 условия: да | нет: <пропущенное условие, sources/...:строка>
  # проверка 3 ожидаемое: да | нет: <строка карточки, пересчёт>
  # вердикт: принято | возврат: <причина> | спор: <довод с цитатой «...» и sources/...:строка>
  # замечание: <необязательно, сколько угодно>

Запуск: python3 tools/pereprogon_polnota.py [--bez-proverki] [--sloi А0,А1] [--kontrol]
  --bez-proverki: не исполнять проверки файлов (быстро, только наличие);
  --kontrol: подсадные по исполнителям и контрольный набор построчно (нужны переменные окружения выше).
"""
import argparse
import collections
import csv
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pereprogon_lib as L  # noqa: E402

SLOI = ("А0", "А1", "А2", "Б")


def audit_ok(path: Path, itog_ispolnitelya: str = ""):
    """(есть ли файл, вердикт или текст ошибки схемы). Находка с итогом исполнителя «держится» и «проверка 2 условия: да»
    требует строки «# искал условие: <условие>, sources/...:строка: <вес и почему не «меняет вывод»>» (версия 2.1)."""
    if not path.exists():
        return False, ""
    head, _, _ = L.read_unit_file(path)
    miss = [k for k in L.AUDIT_KEYS if k not in head]
    if miss:
        return True, "ошибка схемы: нет " + ", ".join(miss)
    v = head["вердикт"][0]
    if v != "принято" and not re.match(r"^возврат:\s*\S", v) and not re.match(r"^спор:\s*\S", v):
        return True, f"ошибка схемы: вердикт «{v}»"
    if v.startswith("спор") and not (re.search(r"«[^»]+»", v) and re.search(r"sources/\S+:\d+", v)):
        return True, "ошибка схемы: «спор» без цитаты «...» и ссылки sources/...:строка"
    for k in L.AUDIT_KEYS[:3]:
        if not re.match(r"^(да|нет:\s*\S)", head[k][0]):
            return True, f"ошибка схемы: «{k}: {head[k][0]}»"
    if itog_ispolnitelya == "держится" and head["проверка 2 условия"][0] == "да":
        isk = [x for x in head.get("искал условие", []) if re.search(r"sources/\S+:\d+", x)]
        if not isk:
            return True, ("ошибка схемы: итог «держится», «проверка 2 условия: да» без «# искал условие: <условие>, "
                          "sources/...:строка: <вес и почему не меняет вывод>»")
    return True, v.split(":")[0]


def itogi(path: Path):
    head, rows, _ = L.read_unit_file(path)
    if "итог" in head:
        return [head["итог"][0]]
    return [(r.get("итог") or "").split(":")[0].strip() for r in rows]


def kontrol_put():
    """Путь к контрольному набору (вне репозитория) из PEREPROGON_KONTROL или None."""
    p = os.environ.get("PEREPROGON_KONTROL", "").strip()
    return Path(p) if p and Path(p).exists() else None


def podsadnye_put():
    """Путь к списку подсадных единиц (вне репозитория) из PEREPROGON_PODSADNYE или None."""
    import os
    p = os.environ.get("PEREPROGON_PODSADNYE", "").strip()
    return Path(p) if p and Path(p).exists() else None


def podsadnye():
    """[{единица, известный дефект, признак}] из файла PEREPROGON_PODSADNYE; без переменной: []."""
    p = podsadnye_put()
    if not p:
        return []
    return list(csv.DictReader(open(p, encoding="utf-8")))


def podsadnye_po_ispolnitelyam(units_by_id, check_files=True):
    """{исполнитель: [(единица, сделана ли, найден ли дефект)]}: единица сделана, если файл есть; найден, если признак
    (регулярное выражение, флаги MULTILINE и IGNORECASE) входит в текст файла."""
    out = {}
    for r in podsadnye():
        uid = r["единица"].strip()
        u = units_by_id.get(uid)
        if not u:
            continue
        f = L.ROOT / u["файл"]
        done = f.exists()
        found = done and bool(re.search(r["признак"], f.read_text(encoding="utf-8"), re.M | re.I))
        out.setdefault(u["исполнитель"], []).append((uid, done, found))
    return out


def dopusk(items):
    """(сделано подсадных, найдено, допуск выполнен): найдено не меньше двух третей сделанных подсадных."""
    done = sum(1 for _, d, _ in items if d)
    found = sum(1 for _, d, fo in items if d and fo)
    return done, found, (3 * found >= 2 * done) if done else None


def kontrol(units_by_id, check_files=True):
    p = kontrol_put()
    out = []
    if not p:
        return out
    for r in csv.DictReader(open(p, encoding="utf-8")):
        ids = [x.strip() for x in r["единицы"].split(";") if x.strip()]
        if ids == ["вне единиц"]:
            out.append((r, "вне единиц", ""))
            continue
        if any((L.PP / "obrazec" / L.unit_filename(i)).exists() for i in ids):
            out.append((r, "раскрыт образцом", "единица разобрана в obrazec/: исполнители её видели, в счёт порога не идёт"))
            continue
        st = re.search(r"ст\.\s*(\d+)", r["норма для сверки"] or "")
        found, where = False, []
        for uid in ids:
            u = units_by_id.get(uid)
            if not u:
                where.append(f"{uid}: нет в списке единиц")
                continue
            f = L.ROOT / u["файл"]
            if not f.exists():
                where.append(f"{uid}: файла нет (исполнитель {u['исполнитель']})")
                continue
            head, rows, _ = L.read_unit_file(f)
            if "итог" in head:
                ok = head["итог"][0] != "держится"
            else:
                ok = any((x.get("итог") or "").strip() != "совпало"
                         and (not st or re.search(r"ст\.\s*" + st.group(1) + r"\b", x.get("норма") or "")) for x in rows)
            where.append(f"{uid}: {'записано' if ok else 'НЕ ЗАПИСАНО'} (исполнитель {u['исполнитель']})")
            found |= ok
        out.append((r, "найдено" if found else "не найдено", "; ".join(where)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bez-proverki", action="store_true")
    ap.add_argument("--sloi", default=",".join(SLOI))
    ap.add_argument("--kontrol", action="store_true")
    a = ap.parse_args()
    sloi = a.sloi.split(",")
    units = list(csv.DictReader(open(L.PP / "edinicy.csv", encoding="utf-8")))
    by_id = {u["единица"]: u for u in units}
    stat = collections.defaultdict(collections.Counter)
    kinds = collections.defaultdict(collections.Counter)
    bad = []
    for u in units:
        s = u["слой"]
        if s not in sloi:
            continue
        isp = u["исполнитель"]
        need_audit = s != "Б" or u["выборка Б"] == "1"
        for key in (("слой", s), ("исполнитель", f"{s} исп. {isp}")):
            stat[key]["единиц"] += 1
            stat[key]["нужен аудит"] += need_audit
        f = L.ROOT / u["файл"]
        if not f.exists():
            continue
        ok = True
        if not a.bez_proverki:
            try:
                errs = (L.check_kartochka(f) if "::" in u["единица"] else L.check_nahodka(f))
            except Exception as e:
                errs = [f"проверка упала: {e}"]
            ok = not errs
            if errs:
                bad.append((u["файл"], errs[:3]))
        aud = L.PP / f"audit{u['аудитор']}" / f.name
        itog_isp = (L.read_unit_file(f)[0].get("итог") or [""])[0].strip() if f.exists() and "::" not in u["единица"] else ""
        has_a, verdict = audit_ok(aud, itog_isp)
        for key in (("слой", s), ("исполнитель", f"{s} исп. {isp}")):
            c = stat[key]
            c["есть файл"] += 1
            c["проверка зелёная"] += ok
            c["есть аудит"] += has_a and need_audit
            c["принято"] += verdict == "принято"
            c["возврат"] += verdict == "возврат"
        for it in itogi(f):
            kinds[s][it or "(пусто)"] += 1
    print("слой | единиц | есть файл | проверка зелёная | нужен аудит | есть аудит | принято | возврат | остаток (нет файла)")
    for s in sloi:
        c = stat[("слой", s)]
        print(f"{s} | {c['единиц']} | {c['есть файл']} | {c['проверка зелёная']} | {c['нужен аудит']} | {c['есть аудит']} | "
              f"{c['принято']} | {c['возврат']} | {c['единиц'] - c['есть файл']}")
    print("\nпо исполнителям (слой исп. N: файлов / единиц, зелёных, принято, возврат)")
    for key in sorted(k for k in stat if k[0] == "исполнитель"):
        c = stat[key]
        print(f"  {key[1]}: {c['есть файл']} / {c['единиц']}, зелёных {c['проверка зелёная']}, принято {c['принято']}, возврат {c['возврат']}")
    print("\nитоги по видам (строки карточек, итоги находок):")
    for s in sloi:
        if kinds[s]:
            print(f"  {s}: " + ", ".join(f"{k} {v}" for k, v in kinds[s].most_common()))
    if bad:
        print(f"\nфайлы с ошибками проверки ({len(bad)}):")
        for f, e in bad[:50]:
            print(f"  {f}: " + " | ".join(e))
    if a.kontrol and podsadnye_put():
        print("\nподсадные (исполнитель: сделано подсадных, найдено, допуск не меньше 2/3):")
        for isp, items in sorted(podsadnye_po_ispolnitelyam(by_id).items(), key=lambda x: int(x[0])):
            done, found, ok = dopusk(items)
            verdict = "нет сделанных подсадных" if ok is None else ("допуск выполнен" if ok else "ДОПУСК НЕ ВЫПОЛНЕН: работа не принимается")
            print(f"  исполнитель {isp}: подсадных {len(items)}, сделано {done}, найдено {found}: {verdict}")
            for uid, d, fo in items:
                print(f"    {uid}: " + ("не сделана" if not d else "найден" if fo else "НЕ НАЙДЕН"))
    if not kontrol_put():
        return
    kn = kontrol(by_id)
    nz = [x for x in kn if x[1] not in ("вне единиц", "раскрыт образцом")]
    fnd = sum(x[1] == "найдено" for x in nz)
    print(f"\nконтрольный набор: найдено {fnd} из {len(nz)} ({100 * fnd // max(len(nz), 1)} %; порог остановки слоёв А: 90 %)")
    if a.kontrol:
        for r, st, where in kn:
            print(f"  {r['источник']}: {st}: {where}")
    txt = (L.ROOT / "docs/v4/k_pereprogonu.md").read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(txt) if l.startswith("модуль и функция |")), len(txt))
    k_lines = [l for l in txt[start + 1:] if " | " in l]
    known = {r["источник"].split(" строка ")[1].rstrip("б") for r, _, _ in kn if r["источник"].startswith("docs/v4/k_pereprogonu.md")}
    if len(k_lines) > len(known):
        print(f"ВНИМАНИЕ: в docs/v4/k_pereprogonu.md строк {len(k_lines)}, в контрольном наборе {len(known)}: дописать новые строки в {kontrol_put()}")

if __name__ == "__main__":
    main()
