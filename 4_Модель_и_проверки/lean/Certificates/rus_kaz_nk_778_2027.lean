/-! Сертификат дефекта текста (этап 11, Н3.4-23). Чистый Lean 4, без Mathlib.
НК ст. 778 п. 1 пп. 2) (нефть, с 1 января 2027 года), таблица ставок налога на добычу полезных ископаемых по объёму годовой добычи. Ставки при цене 20 долларов за баррель
(первая ячейка строки): строка 9 «до 10 000 000 тонн» 29%, строка 10 русский текст «свыше 10 000 000 тонн» 32%. В казахском тексте у строк 9 и 10 одна подпись «10 000 000 тоннаға дейін»
(до 10 000 000 тонн), строка 10 должна быть «10 000 000 тоннадан жоғары» (как в таблице 2026 года). Подпись кодируется верхней границей и признаком «до» (0) или «свыше» (1).
Источник: sources/nk2025_rus.txt, sources/nk2025_kaz.txt, ст. 778; проверка ячеек nk/analysis/rus_kaz.py::table_778_2027. -/

/-- Строка таблицы: номер, верхняя граница объёма в тоннах, признак (0 «до», 1 «свыше»), ставка в процентах при 20 долларах. -/
structure Stroka where
  nomer : Nat
  granica : Nat
  priznak : Nat
  stavka : Nat

def rus9 : Stroka := { nomer := 9, granica := 10000000, priznak := 0, stavka := 29 }
def rus10 : Stroka := { nomer := 10, granica := 10000000, priznak := 1, stavka := 32 }
def kaz9 : Stroka := { nomer := 9, granica := 10000000, priznak := 0, stavka := 29 }
def kaz10 : Stroka := { nomer := 10, granica := 10000000, priznak := 0, stavka := 32 }

/-- Подписи объёма (граница и признак) строк 9 и 10 в русском тексте различаются. -/
theorem rus_podpisi_razlichny : (rus9.granica, rus9.priznak) ≠ (rus10.granica, rus10.priznak) := by decide
/-- В казахском тексте подписи строк 9 и 10 совпадают, а ставки разные: один диапазон, два значения. -/
theorem kaz_podpisi_sovpadayut : (kaz9.granica, kaz9.priznak) = (kaz10.granica, kaz10.priznak) := by decide
theorem kaz_stavki_razlichny : kaz9.stavka ≠ kaz10.stavka := by decide
/-- Ставки и номера строк в двух текстах равны, различается только признак строки 10. -/
theorem stavki_ravny : rus9.stavka = kaz9.stavka ∧ rus10.stavka = kaz10.stavka := by decide
theorem tolko_priznak_raznyi : rus10.priznak ≠ kaz10.priznak ∧ rus10.granica = kaz10.granica := by decide
