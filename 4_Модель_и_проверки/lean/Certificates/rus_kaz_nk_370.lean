/-! Сертификат дефекта текста (этап 11, Б3-15; Н3.4-20). Чистый Lean 4, без Mathlib.
НК ст. 370 пп. 15): русский текст «согласно статье 399» (прибыль КИК в ИПН), казахский «339-бабына» (убыток от предпринимательской деятельности).
Предметы целей: ст. 399 = прибыль КИК (1), ст. 339 = убыток (2); требуется предмет 1.
Источник: sources/nk2025_rus.txt, sources/nk2025_kaz.txt, sources/social_rus.txt, sources/social_kaz.txt. -/

def predmet_rus : Nat := 399
def predmet_kaz : Nat := 339
def tema (st : Nat) : Nat := if st = 399 then 1 else if st = 339 then 2 else 0
theorem otsylki_razlichny : predmet_rus ≠ predmet_kaz := by decide
theorem kaz_ne_o_pribyli_kik : tema predmet_kaz ≠ 1 ∧ tema predmet_rus = 1 := by decide
