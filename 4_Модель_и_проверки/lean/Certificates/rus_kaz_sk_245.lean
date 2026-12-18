/-! Сертификат дефекта текста (этап 11, Б3-15; Н3.4-20). Чистый Lean 4, без Mathlib.
СК ст. 245 п. 3 ч. 1 и 3: русский текст «подпункте 4) части первой статьи 243» (доход по ГПХ), казахский «243-бабы бірінші бөлігінің 1) тармақшасында» (работники).
Подпункты СК ст. 243 ч. 1: 1) работники, 4) договоры гражданско-правового характера с налоговыми агентами; п. 1 ст. 245 уже задаёт объект для пп. 1).
Источник: sources/nk2025_rus.txt, sources/nk2025_kaz.txt, sources/social_rus.txt, sources/social_kaz.txt. -/

def pp_rus : Nat := 4
def pp_kaz : Nat := 1
def tema_243 (pp : Nat) : Nat := if pp = 1 then 1 else if pp = 4 then 4 else 0   -- 1 = работники, 4 = ГПХ
theorem otsylki_razlichny : pp_rus ≠ pp_kaz := by decide
/-- По казахскому тексту отсылка ведёт к работникам, а не к лицам по ГПХ. -/
theorem kaz_vedet_k_rabotnikam : tema_243 pp_kaz = 1 ∧ tema_243 pp_rus = 4 := by decide
