/-! Сертификат дефекта текста (этап 11, Б3-15; Н3.4-20). Чистый Lean 4, без Mathlib.
НК ст. 821 (объект единого платежа): русский текст «доход работника ... предусмотренный статьей 426», казахский «осы Кодекстің 420-бабында».
Предметы целей: ст. 426 = доход работника (1), ст. 420 = декларация по ИПН по предпринимательской деятельности (2); требуется предмет 1.
Источник: sources/nk2025_rus.txt, sources/nk2025_kaz.txt, sources/social_rus.txt, sources/social_kaz.txt. -/

def predmet_rus : Nat := 426
def predmet_kaz : Nat := 420
def tema (st : Nat) : Nat := if st = 426 then 1 else if st = 420 then 2 else 0
theorem otsylki_razlichny : predmet_rus ≠ predmet_kaz := by decide
/-- Казахская цель (ст. 420) не о доходе работника, а русская (ст. 426) о нём. -/
theorem kaz_ne_o_dohode_rabotnika : tema predmet_kaz ≠ 1 ∧ tema predmet_rus = 1 := by decide
