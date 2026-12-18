"""Сертификат lean/Certificates/rus_kaz_razbor_novoe.lean: строки класса «настоящее новое» из docs/v3/llm_rus_kaz_razbor.csv (Б3-48 п. 4)."""
import csv, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = list(csv.reader(open(ROOT/"docs/v3/llm_rus_kaz_razbor.csv", encoding="utf-8")))[1:]
def esc(s): return s.replace("\\", " ").replace('"', "«").replace("\n", " ").strip()
sel = [r for r in rows if r[7].startswith("настоящее")]
ents = []
for r in sel:
    gde = f"{r[0]} ст. {r[1]} {r[3]}".replace("НК ст. 50 п. 1", "п. 1").strip() if not r[3].startswith(("НК", "ст.")) else f"{r[0]} {r[3]}".replace("НК НК", "НК").replace("НК ст.", "ст.", 0)
    ents.append(f'    ⟨"{esc(gde)}", "{esc(r[4])}", "{esc(r[5])}"⟩')
head = f'''/-! Сертификат расхождений рус/каз (этап 11, Б3-48 п. 4). Чистый Lean 4, без Mathlib.
Выписка: {len(sel)} строк класса «настоящее» из docs/v3/llm_rus_kaz_razbor.csv (пометки русского и казахского текстов, как записал разбор). Для строк НК обе пометки лежат в первом поле, второе пусто.
Проверка 06.12.2026: фрагменты в «» найдены дословно в sources (grep после сжатия пробелов), кроме казахской части ст. 50 п. 1, обеих частей ст. 283 п. 5 и ст. 420 п. 1 (многоточия и склейки в пометках). Скрипт scripts/gen_rus_kaz_razbor_lean.py. Смысл расхождений: docs/v3/nahodki.md (Н3.6-26 - Н3.6-40). -/

set_option maxRecDepth 100000

structure Mesto where
  gde : String
  rus : String
  kaz : String

def mesta : List Mesto :=
  [
'''
tail = f'''  ]

theorem chislo_mest : mesta.length = {len(sel)} := by decide
/-- Во всех местах пометка русского текста непуста и отлична от пометки казахского. -/
theorem rus_ne_kaz : ∀ m ∈ mesta, m.rus ≠ "" ∧ m.rus ≠ m.kaz := by decide
'''
(ROOT/"lean/Certificates/rus_kaz_razbor_novoe.lean").write_text(head + ",\n".join(ents) + "\n" + tail, encoding="utf-8")
print(len(sel))
