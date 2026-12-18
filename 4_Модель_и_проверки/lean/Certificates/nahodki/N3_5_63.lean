/-! Сертификат находки Н3.5-63 (реестр см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 629 п. 2, таблица, строки 1.10-1.13 (косуля, северная и южная части ареала).
Официальный текст: sources/nk/st_0629.txt (НК РК, редакция 2026, adilet.zan.kz), строки 51-66.
Утверждение: ставка зависит от «северной» и «южной части ареала», в строках таблицы нет границы частей (широты, областей, километров); самец косули: 4 МРП на севере и 3 МРП на юге (вариант Б развилки Р2-2-1), при МРП 4 325 тг это 17 300 и 12 975 тг, разница 4 325 тг за особь.
Данные: МРП 4 325 тг (sources/budget2026_rus.txt, ст. 8), число 4 по Р2-2-1 вариант Б (колонка любительской и спортивной охоты). -/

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

/-- Ст. 629 п. 2, строки 1.10-1.13 таблицы (дословно, строки файла 51-66 через пробел). -/
def vypiska_kosulya : String := "1.10. косуля (северная часть ареала, самец) 4 1.11. косуля (северная часть ареала, самка, сеголетка) - 3 1.12. косуля (южная часть ареала, самец) - 3 1.13. косуля (южная часть ареала, самка, сеголетка) - 2 1.14."

/-- В выписке есть названия северной и южной частей ареала. -/
theorem est_chasti : contains vypiska_kosulya "северная часть ареала, самец" = true ∧ contains vypiska_kosulya "южная часть ареала, самец" = true := by decide +kernel
/-- В выписке нет границы частей: слов о границе, широте, области и километрах. -/
theorem net_granitsy : contains vypiska_kosulya "границ" = false ∧ contains vypiska_kosulya "широт" = false ∧ contains vypiska_kosulya "област" = false ∧ contains vypiska_kosulya "км" = false := by decide +kernel
/-- Ставка в тенге: число МРП на МРП 4 325 тг. -/
def plata (mrp_chislo : Nat) : Nat := mrp_chislo * 4325
/-- Самец косули: 4 МРП на севере 17 300 тг, 3 МРП на юге 12 975 тг. -/
theorem primer : plata 4 = 17300 ∧ plata 3 = 12975 := by decide
/-- Утверждение находки: от отнесения места охоты к части ареала зависит 4 325 тг за особь (один МРП), правила отнесения в тексте нет. -/
theorem raznitsa : plata 4 - plata 3 = 4325 := by decide
