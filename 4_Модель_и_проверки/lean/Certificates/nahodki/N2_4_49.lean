/-! Сертификат находки Н2-4-49 (реестр, см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib. Выписки копирует программа scripts/gen_sertifikaty_i4*.py.
Норма: НК ст. 667 п. 1 пп. 1) (пошлина за удостоверение отчуждения городской недвижимости). МРП 2026: sources/budget2026_rus.txt ст. 7 пп. 4) (строка 35), 4 325 тг.
Официальный текст: sources/nk/st_0667.txt (НК РК 2025, Кодекс № 214-VIII, файлы по статьям, источник adilet.zan.kz), строки 3-11.
Утверждение: сделка с сыном на 129 750 тг (30 МРП) облагается 1 МРП = 4 325 тг, а на 129 751 тг 5 МРП = 21 625 тг: скачок на 17 300 тг от одного тенге, в 5 раз; для других лиц 12 975 против 30 275 тг. Условия (перепроверка 10.12.2026, docs/v5/pereprogon/1/Н2-4-49.csv): городская недвижимость, обе стороны физические лица (если одной из сторон является юридическое лицо, 10 МРП при любой стоимости), покупка не за счёт ипотечного жилищного займа (иначе 2 МРП при любой стоимости), покупатель не освобождён от пошлины (ст. 667 п. 2); МРП 4 325 на дату уплаты (ст. 664 п. 2: при другом МРП порог и скачок в тенге другие). Ровно 30 МРП относится к нижней ставке по смыслу слов «свыше 30 МРП»: «до 30 МРП» сказано без «включительно».
Данные: городская недвижимость, стороны физические лица, МРП 4 325. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в образце N3_8_6.lean). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Ст. 667 п. 1 пп. 1): две ступени по стоимости (дословно из sources/nk/st_0667.txt). -/
def vypiska_p1 : String := "стоимостью до 30 МРП: детям, супругу (супруге), родителям, родным братьям и сестрам, внукам – 1 МРП; другим лицам – 3 МРП; стоимостью свыше 30 МРП: детям, супругу (супруге), родителям, родным братьям и сестрам, внукам – 5 МРП; другим лицам – 7 МРП;"

/-- Ступени: «до 30 МРП» и «свыше 30 МРП». -/
theorem soderzhit_p1_1 : contains vypiska_p1 "стоимостью до 30 МРП" = true := by decide +kernel

/-- Родственникам до 30 МРП: 1 МРП, другим 3 МРП. -/
theorem soderzhit_p1_2 : contains vypiska_p1 "внукам – 1 МРП; другим лицам – 3 МРП" = true := by decide +kernel

/-- Свыше 30 МРП: родственникам 5 МРП, другим 7 МРП. -/
theorem soderzhit_p1_3 : contains vypiska_p1 "внукам – 5 МРП; другим лицам – 7 МРП" = true := by decide +kernel

def mrp : Nat := 4325
/-- Пошлина в тенге: стоимость сделки в тенге, родственник ли покупатель. -/
def poshlina (cena : Nat) (rodstvennik : Bool) : Nat :=
  mrp * (if cena ≤ 30 * mrp then (if rodstvennik then 1 else 3) else (if rodstvennik then 5 else 7))
theorem porog_30_mrp : 30 * mrp = 129750 := by decide
/-- Сын: 129 750 тг дают 4 325, 129 751 тг дают 21 625. -/
theorem syn : poshlina 129750 true = 4325 ∧ poshlina 129751 true = 21625 := by decide
/-- Скачок 17 300 тг от одного тенге цены, в пять раз. -/
theorem skachok_syn : poshlina 129751 true - poshlina 129750 true = 17300 ∧ poshlina 129751 true = 5 * poshlina 129750 true := by decide
/-- Чужие: 12 975 против 30 275 тг. -/
theorem chuzhie : poshlina 129750 false = 12975 ∧ poshlina 129751 false = 30275 := by decide
/-- Занижение цены в договоре на 1 тг экономит 17 300 тг: выигрыш в тенге при цене чуть выше порога. -/
theorem vygoda_zanizheniya : poshlina 129751 true - poshlina 129750 true = 17300 := by decide
/-- Пошлина не растёт пропорционально: цена 129 751 в 100 раз дороже цены 1 297, а пошлина лишь в 5 раз выше, чем у цены до порога. -/
theorem ne_proportsionalno : poshlina 129751 true = 5 * poshlina 1297 true := by decide

