/-! Сертификат находки Н2-4-44 (реестр см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 166 п. 11 (не производится возврат НДС при любом из семи оснований, в том числе пп. 5) недоимка у поставщика); развилка Р2-4-16.
Официальный текст: sources/nk/st_0166.txt (Налоговый кодекс РК, редакция 2026, adilet.zan.kz), строки 41, 48.
Утверждение: заявлено к возврату 100 млн тг НДС, подтверждено 95 млн; из-за недоимки 1 000 тг у непосредственного поставщика по тексту возврат не производится вообще (вариант А: 0 из 95 млн); вариант Б, по поставщикам, текстом не подтверждён.
Данные: заявлено 100 млн, подтверждено 95 млн, недоимка 1 000 тг (суммы в тыс. тг); доля поставщика в варианте Б (5 000 тыс. тг) условная, служит только иллюстрацией. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в образце N3_8_6). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Абзац п. 11 (дословно из официального файла). -/
def vypiska_p11 : String := "Не производится возврат налога на добавленную стоимость по результатам тематической налоговой проверки в случаях, если:"

/-- Подпункт 5) (дословно из официального файла). -/
def vypiska_pp5 : String := "5) имеется недоимка по налогу на добавленную стоимость у непосредственного поставщика;"

/-- «Не производится возврат ... в случаях, если»: формулировка относится к возврату целиком, без указания части. -/
theorem ne_proizvoditsya : contains vypiska_p11 "Не производится возврат налога на добавленную стоимость" = true := by decide +kernel
theorem net_chasti : contains vypiska_p11 "в части" = false := by decide +kernel
/-- Основание пп. 5): недоимка у непосредственного поставщика. -/
theorem pp5 : contains vypiska_pp5 "недоимка по налогу на добавленную стоимость у непосредственного поставщика" = true := by decide +kernel
/-- Вариант А: любое основание обнуляет весь возврат; вариант Б: не возвращается только часть по этому поставщику. Суммы в тыс. тг. -/
def vozvrat_A (podtverzhdeno : Nat) (osnovanie : Bool) : Nat := if osnovanie then 0 else podtverzhdeno
def vozvrat_B (podtverzhdeno chast_postavshchika : Nat) (osnovanie : Bool) : Nat := if osnovanie then podtverzhdeno - chast_postavshchika else podtverzhdeno
/-- Заявлено 100 млн, подтверждено 95 млн, недоимка у поставщика 1 000 тг: по варианту А возврат 0. -/
theorem A_nol : vozvrat_A 95000 true = 0 := by decide
/-- По варианту Б (при доле поставщика, например, 5 000 тыс.) возвращается остаток, а недоимка 1 тыс. тг не влияет на 90 млн. -/
theorem B_chast : vozvrat_B 95000 5000 true = 90000 := by decide
/-- Недоимка 1 000 тг (1 тыс. тг) лишает возврата 95 млн тг по варианту А. -/
theorem obryv : vozvrat_A 95000 false - vozvrat_A 95000 true = 95000 := by decide
