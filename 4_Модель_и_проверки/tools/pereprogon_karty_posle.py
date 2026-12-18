"""Перепроверка карточек функций на текущем ядре: каждая пара «вызов / ожидаемое по норме» исполняется заново.
Запуск из корня клона: python3 tools/pereprogon_karty_posle.py [выход.csv]. Ядро и карточки не меняет."""
import csv, sys, signal
from pathlib import Path
sys.path.insert(0, "tools"); sys.path.insert(0, ".")
import pereprogon_lib as L

out = sys.argv[1] if len(sys.argv) > 1 else "karty_posle.csv"
rows_out = []

class TO(Exception): pass
def _alarm(*a): raise TO("таймаут 60 с")
signal.signal(signal.SIGALRM, _alarm)

def proba(call, exp, uid):
    call, exp = (call or "").strip(), (exp or "").strip()
    if not call or not exp:
        return "нет вызова", ""
    try:
        signal.alarm(60)
        e = L.parse_expected(exp, uid)
        r = L.run_call_exp(call, uid, e)
        signal.alarm(0)
        return ("совпало" if L.same(r, e) else "не совпало"), repr(r)[:120]
    except Exception as ex:
        signal.alarm(0)
        return "ошибка вызова", (type(ex).__name__ + ": " + str(ex))[:160]

files = sorted(p for p in Path("docs/v5/pereprogon").glob("[0-9]*/nk.*.csv"))
for f in files:
    head, rows, _ = L.read_unit_file(f)
    uid = (head.get("единица") or [""])[0]
    for i, r in enumerate(rows):
        a, ra = proba(r.get("вызов выполнено"), r.get("ожидаемое выполнено"), uid)
        b, rb = proba(r.get("вызов не выполнено"), r.get("ожидаемое не выполнено"), uid)
        rows_out.append(dict(fajl=str(f), unit=uid, stroka=i + 1, norma=r.get("норма", ""), itog_bylo=(r.get("итог") or "").strip(),
                             vyp=a, vyp_rez=ra, nev=b, nev_rez=rb))
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_out[0])); w.writeheader(); w.writerows(rows_out)

from collections import Counter
def kl(r):
    s = {r["vyp"], r["nev"]} - {"нет вызова"}
    if not s: return "нет вызова"
    if "ошибка вызова" in s: return "ошибка вызова"
    return "не совпало" if "не совпало" in s else "совпало"
c = Counter((r["itog_bylo"].split(":")[0][:22], kl(r)) for r in rows_out)
for k, v in sorted(c.items()): print(f"{k[0]:24} -> {k[1]:14} {v}")
print("карточек", len(files), "строк", len(rows_out))
