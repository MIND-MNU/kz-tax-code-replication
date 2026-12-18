/-! Сертификат находки Н2-4-35 (реестр см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 423 п. 1 пп. 2) (наличные деньги в сумме, не превышающей предел 10000-кратного МРП); развилка Р2-4-14.
Официальный текст: sources/nk/st_0423.txt (Налоговый кодекс РК, редакция 2026, adilet.zan.kz), строки 14.
Утверждение: наличные 50 млн тг в декларации об активах: по одному чтению показывается не более предела 43,25 млн (10 000 МРП), по другому вся сумма 50 млн; расхождение 6,75 млн тг.
Данные: МРП 2026 года 4 325 тг (sources/budget2026_rus.txt), наличные 50 млн тг. -/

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

/-- Подпункт про наличные (дословно из официального файла). -/
def vypiska_nal : String := "наличные деньги, которые указываются в сумме, не превышающей предел 10000-кратного размера месячного расчетного показателя;"

/-- Текст: наличные «указываются в сумме, не превышающей предел 10000-кратного размера МРП». -/
theorem tekst : contains vypiska_nal "указываются в сумме, не превышающей предел 10000-кратного размера месячного расчетного показателя" = true := by decide +kernel
def mrp : Nat := 4325
def predel : Nat := 10000 * mrp
/-- Чтение А: показывается не более предела (предел ограничивает указываемую сумму). -/
def ukazat_A (x : Nat) : Nat := if x < predel then x else predel
/-- Чтение Б: предел только условие обязанности, указывается вся сумма. -/
def ukazat_B (x : Nat) : Nat := x
theorem predel_43_25 : predel = 43250000 := by decide
/-- Наличные 50 млн тг: по чтению А в декларации 43,25 млн. -/
theorem A_50m : ukazat_A 50000000 = 43250000 := by decide
/-- По чтению Б показывается 50 млн: чтения расходятся на 6,75 млн тг. -/
theorem B_50m : ukazat_B 50000000 = 50000000 ∧ ukazat_B 50000000 - ukazat_A 50000000 = 6750000 := by decide
