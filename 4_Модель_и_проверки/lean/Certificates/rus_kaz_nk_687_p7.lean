/-! Сертификат расхождения рус/каз (этап 11, Н3.5-15, Б3-48 п. 4). Чистый Lean 4, без Mathlib.
НК ст. 687 п. 7 (sources/nk/st_0687.txt; sources/nk2025_kaz.txt): срок «в течение пяти рабочих дней со дня получения сведений» есть в русском тексте, в казахском («мәліметтерді алған күннен бастап») срока нет.
Расчёт проверен без компиляции Lean, компилирует основная сессия. -/

def srok_rus : Option Nat := some 5
def srok_kaz : Option Nat := none

theorem rus_est : srok_rus = some 5 := by decide
theorem kaz_net : srok_kaz = none := by decide
theorem teksty_razlichny : srok_rus ≠ srok_kaz := by decide
