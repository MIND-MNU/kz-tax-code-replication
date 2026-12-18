/-! Сертификат дефекта текста (этап 11, Б3-16). Чистый Lean 4, без Mathlib.
Соцкодекс ст. 249 п. 1: подпункты, в которых есть предел «50-кратный минимальный размер заработной платы» (50 еселенген):
русский текст пп. 1), 2), 3); казахский текст пп. 1), 3) (в пп. 2) нет). Источник: sources/social_rus.txt, sources/social_kaz.txt; Н3.4-17. -/

def predel_rus : List Nat := [1, 2, 3]
def predel_kaz : List Nat := [1, 3]

theorem pp2_est_v_rus : 2 ∈ predel_rus := by decide
theorem pp2_net_v_kaz : 2 ∉ predel_kaz := by decide

/-- ОПВ ИП в месяц при доходе 10 000 000 и МЗП 85 000: рус min(доход, 50 МЗП) * 10% = 425 000, каз без предела 1 000 000. -/
def opv (dohod predel_mzp : Nat) : Nat := (min dohod (predel_mzp * 85000)) / 10
theorem opv_primer : opv 10000000 50 = 425000 ∧ opv 10000000 1000000 = 1000000 := by decide
