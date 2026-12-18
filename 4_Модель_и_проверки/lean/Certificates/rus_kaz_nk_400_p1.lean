/-! Сертификат расхождения рус/каз (этап 11, Н3.5-14, Б3-48 п. 4). Чистый Lean 4, без Mathlib.
НК ст. 400 п. 1 пп. 4), 5) абз. 3 (sources/nk/st_0400.txt; sources/nk2025_kaz.txt): доля имущества недропользователей.
Русский текст: «составляет не более 50 процентов» (доля ≤ 50), казахский: «50 пайыздан аз болады» (доля < 50). При доле ровно 50% тексты расходятся.
Расчёт проверен без компиляции Lean, компилирует основная сессия. -/

def rus_uslovie (dolya : Nat) : Bool := dolya ≤ 50
def kaz_uslovie (dolya : Nat) : Bool := dolya < 50

/-- Ровно 50%: по русскому тексту условие выполнено. -/
theorem rus_50 : rus_uslovie 50 = true := by decide
/-- Ровно 50%: по казахскому тексту нет. -/
theorem kaz_50 : kaz_uslovie 50 = false := by decide
/-- Ниже 50% тексты согласны. -/
theorem soglasie_49 : rus_uslovie 49 = kaz_uslovie 49 := by decide
