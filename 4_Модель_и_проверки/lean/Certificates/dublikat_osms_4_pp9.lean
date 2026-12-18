/-! Сертификат дефекта текста (Б3-94 п. 2): закон об ОСМС ст. 4 пп. 9) напечатан дважды в русском тексте и один раз в казахском. Чистый Lean 4, без Mathlib.
Выписки: sources/osms_rus.txt строки 53 и 54 (sources/osms/st_0004.txt строки 11 и 12), sources/osms_kaz.txt строка 52 (scripts/gen_sertifikat_osms27.py). Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/
set_option maxRecDepth 100000
def rus_pp9_a : String := "9) возвратности средств от субъектов здравоохранения при неисполнении или ненадлежащем исполнении обязательств по договору закупа услуг."
def rus_pp9_b : String := "9) возвратности средств от субъектов здравоохранения при неисполнении или ненадлежащем исполнении обязательств по договору закупа услуг."
/-- Две строки пп. 9) в русском тексте совпадают. -/
theorem rus_dubl : rus_pp9_a = rus_pp9_b := by decide
/-- Номера подпунктов ст. 4 по тексту: русский 1)-8), 9), 9); казахский 1)-9). -/
def nomera_rus : List Nat := [1, 2, 3, 4, 5, 6, 7, 8, 9, 9]
def nomera_kaz : List Nat := [1, 2, 3, 4, 5, 6, 7, 8, 9]
theorem devyat_dvazhdy_rus : nomera_rus.count 9 = 2 := by decide
theorem devyat_odin_raz_kaz : nomera_kaz.count 9 = 1 := by decide
