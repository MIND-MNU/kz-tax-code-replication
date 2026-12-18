"""Статус карточек функций после правки ядра: docs/v5/pereprogon/POSLE_YADRA.csv.

Правка ядра (docs/v5/yadro/*.md) изменила функции, по которым сплошной перепрогон писал карточки. Узкий перепрогон обновил
только карточки основных расчётов (nk/run.py, nk/run2.py, nk/total.py, nk/vat_pop.py, nk/verify/thresholds.py). Остальные
карточки описывают прежний код: их строки «расхождение» теперь совпадают с нормой, а проверка полноты (мутанты, покрытие новых
параметров, чтение статей) их не пропускает. Перечень называет по каждой карточке запись правки и итог построчной сверки.

Столбцы: карточка; единица; запись правки ядра (файлы docs/v5/yadro, которые называют карточку); статус («обновлена»: проверка
check_kartochka чистая и карточка названа в записи правки; «не затронута»: чистая и в записях не названа; «ждёт обновления»:
проверка даёт замечания); строк; было «расхождение»; из них теперь совпало с нормой (оба вызова дают ожидаемое по норме);
было «совпало», теперь нет (вызов даёт другое или падает: функция изменена, строку надо переписать); замечаний проверки.

Запуск из корня клона: python3 tools/pereprogon_posle_yadra.py [процессов]. Идёт долго (мутанты). Ядро и карточки не меняет.
"""
import csv
import signal
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "v5" / "pereprogon" / "POSLE_YADRA.csv"
COLS = ["карточка", "единица", "запись правки ядра", "статус", "строк", "было расхождение", "из них совпало с нормой",
        "было совпало, теперь нет", "замечаний проверки"]
ZHDET, OBNOVLENA, NE_ZATRONUTA = "ждёт обновления", "обновлена", "не затронута"


class _Dolgo(Exception):
    pass


def _alarm(*_):
    raise _Dolgo("таймаут")


def _proba(L, call, exp, uid):
    call, exp = (call or "").strip(), (exp or "").strip()
    if not call or not exp:
        return "нет вызова"
    try:
        signal.alarm(60)
        e = L.parse_expected(exp, uid)
        r = L.run_call_exp(call, uid, e)
        signal.alarm(0)
        return "совпало" if L.same(r, e) else "не совпало"
    except BaseException:
        signal.alarm(0)
        return "ошибка вызова"


def one(p):
    import pereprogon_lib as L
    path = Path(p)
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(1500)
    try:
        errs = L.check_kartochka(path)
    except BaseException as e:
        errs = [f"проверка не выполнена: {type(e).__name__}: {e}"[:200]]
    signal.alarm(0)
    head, rows, _ = L.read_unit_file(path)
    uid = (head.get("единица") or [""])[0]
    bylo = zakryto = slomano = 0
    for r in rows:
        itog = (r.get("итог") or "").strip()
        if not (itog.startswith("расхождение") or itog == "совпало"):
            continue
        a = _proba(L, r.get("вызов выполнено"), r.get("ожидаемое выполнено"), uid)
        b = _proba(L, r.get("вызов не выполнено"), r.get("ожидаемое не выполнено"), uid)
        ok = "совпало" in (a, b) and all(x in ("совпало", "нет вызова") for x in (a, b))
        if itog.startswith("расхождение"):
            bylo += 1
            zakryto += ok
        elif not ok and (a, b) != ("нет вызова", "нет вызова"):
            slomano += 1
    return str(path.relative_to(ROOT)), uid, len(rows), bylo, zakryto, slomano, len(errs)


def main(n):
    import pereprogon_lib as L
    yadro = {f.name: f.read_text(encoding="utf-8") for f in sorted((ROOT / "docs" / "v5" / "yadro").glob("*.md"))}
    files = [str(p) for p in L.unit_files("kartochka")]
    with Pool(n) as pool:
        res = sorted(pool.imap_unordered(one, files, chunksize=2))
    out = []
    for rel, uid, rows, bylo, zakryto, slomano, errs in res:
        zapisi = "; ".join(f"docs/v5/yadro/{k}" for k, t in yadro.items() if Path(rel).name in t and k != "SOSTOYANIE.md")
        status = ZHDET if errs else (OBNOVLENA if zapisi else NE_ZATRONUTA)
        out.append(dict(zip(COLS, [rel, uid, zapisi, status, rows, bylo, zakryto, slomano, errs])))
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(out)
    for s in (OBNOVLENA, NE_ZATRONUTA, ZHDET):
        print(s, sum(r["статус"] == s for r in out))
    print("строк «расхождение»", sum(r["было расхождение"] for r in out), "из них совпало с нормой",
          sum(r["из них совпало с нормой"] for r in out), "| было «совпало», теперь нет", sum(r["было совпало, теперь нет"] for r in out))
    bez = [r["карточка"] for r in out if r["статус"] == ZHDET and not r["запись правки ядра"]]
    if bez:
        print("ждут обновления без записи правки ядра:", *bez, sep="\n  ")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
