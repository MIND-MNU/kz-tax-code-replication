"""Генератор сертификатов находок: выписки берутся программой из официального файла.
Спецификация: словарь (см. sert_specs_*.py). Запуск: python3 tools/gen_sert.py <модуль_спецификаций>"""
import re, sys, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
PRE = '''
set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8. -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList
'''
def esc(s): return s.replace('\\', '\\\\').replace('"', '\\"')
def extract(path, start, end=None):
    t = re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8"))
    i = t.find(start)
    assert i >= 0, f"{path}: нет «{start}»"
    if end is None: return start
    j = t.find(end, i); assert j >= 0, f"{path}: нет конца «{end}»"
    return t[i:j + len(end)]
def gen(sp):
    paths = sp["src"]
    h = [f"Сертификат находки {sp['id']} (реестр {sp['reestr']}).", f"Норма: {sp['norma']}",
         "Официальный текст: " + ", ".join(paths) + (" " + sp["src_note"] if sp.get("src_note") else ""),
         f"Утверждение: {sp['utv']}", f"Данные: {sp['data']}"]
    out = ["/-! " + "\n".join(h) + " -/", PRE]
    vt = {}
    for name, path, a, b, doc in sp["vyp"]:
        v = extract(path, a, b); vt[name] = v
        out.append(f"/-- {doc} -/\ndef vypiska_{name} : String := \"{esc(v)}\"\n")
    for tn, vn, needle, doc in sp["has"]:
        assert needle in vt[vn], f"{sp['id']}: «{needle}» нет в выписке {vn}"
        out.append(f"/-- {doc} -/\ntheorem {tn} : contains vypiska_{vn} \"{esc(needle)}\" = true := by decide +kernel\n")
    for tn, vn, needle, doc in sp.get("hasnot", []):
        assert needle not in vt[vn], f"{sp['id']}: «{needle}» есть в выписке {vn}"
        out.append(f"/-- {doc} -/\ntheorem {tn} : contains vypiska_{vn} \"{esc(needle)}\" = false := by decide +kernel\n")
    out.append(sp["lean"].strip() + "\n")
    f = ROOT / sp["file"]; f.write_text("\n".join(out), encoding="utf-8")
if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("m", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for sp in m.SPECS:
        if len(sys.argv) > 2 and sp["id"] not in sys.argv[2:]: continue
        gen(sp); print("ok", sp["id"])
