/-! Сертификат дефекта текста (этап 11, пункты 11.4, 11.49; Б3-13 п. 1). Чистый Lean 4, без Mathlib.
Соцкодекс ст. 58 п. 1: комиссия ЕНПФ в месяц от пенсионных активов в тысячных долях процента: 8 (0,008 %, русский) и 80 (0,08 %, казахский),
«но не более величины, определяемой как произведение 0,04-кратного месячного расчетного показателя и количества индивидуальных пенсионных счетов» (в обоих текстах).
Источник: sources/social_rus.txt, sources/social_kaz.txt; docs/v3/nahodki.md Н3.4-16. МРП 4 325 (sources/budget2026_rus.txt, ст. 7 пп. 4)). -/

def rus_milli_pct : Nat := 8
def kaz_milli_pct : Nat := 80
def mrp : Nat := 4325

theorem texts_differ : rus_milli_pct ≠ kaz_milli_pct := by decide
theorem tenfold : kaz_milli_pct = 10 * rus_milli_pct := by decide

/-- Комиссия в месяц: активы * доля / 100 000 (тысячные доли процента), не более предела 0,04 * МРП * счета = 4 * МРП * счета / 100. -/
def commission (activa milli schet : Nat) : Nat :=
  min (activa * milli / 100000) (4 * mrp * schet / 100)

/-- 50 000 счетов: предел 8 650 000, рус 800 000, каз 8 000 000 (расхождение в 10 раз). -/
theorem example_50000 : commission 10000000000 rus_milli_pct 50000 = 800000 ∧ commission 10000000000 kaz_milli_pct 50000 = 8000000 := by decide

/-- 10 000 счетов: предел 1 730 000, рус 800 000, каз 1 730 000 (предел ниже казахской величины, разница 2,2 раза). -/
theorem example_10000 : commission 10000000000 rus_milli_pct 10000 = 800000 ∧ commission 10000000000 kaz_milli_pct 10000 = 1730000 := by decide
