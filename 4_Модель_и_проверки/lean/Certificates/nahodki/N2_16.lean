/-! Сертификат находки Н2-16 (реестр docs/v2/nahodki.md).
Норма: НК ст. 621 п. 1 строки 1 и 4: плата за блок по лицензии на разведку ТПИ зависит от числа блоков и применяется ставка строки ко всем блокам.
Официальный текст: sources/nk/st_0621.txt
Утверждение: Первые 36 месяцев: 69 блоков платят 69 x 15 МРП = 1 035 МРП = 4 476 375 тг, 70 блоков 70 x 30 МРП = 2 100 МРП = 9 082 500 тг: один блок добавляет 1 065 МРП (4 606 125 тг, +103 %). С 85-го месяца: два участка по 29 блоков (по 60 МРП) платят 3 480 МРП = 15 051 000 тг, одна лицензия на 58 блоков (по 80 МРП) 4 640 МРП = 20 068 000 тг: дробление на лицензии выгодно.
Данные: МРП 4 325 тг; число блоков 69, 70, 29 (дважды), 58. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8. -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Ст. 621 п. 1, строка 1 (дословно). -/
def vypiska_r1 : String := "1. с 1 по 36 месяцы действия лицензии на разведку, за 1 блок 15, если количество блоков менее 70; 30, если количество блоков от 70 до 120"

/-- Ст. 621 п. 1, строка 4, ставки (дословно). -/
def vypiska_r4 : String := "60, если количество блоков менее 30; 80, если количество блоков от 30 до 80"

/-- 15 МРП при числе блоков менее 70. -/
theorem r1a : contains vypiska_r1 "15, если количество блоков менее 70" = true := by decide +kernel

/-- 30 МРП при числе блоков от 70 до 120. -/
theorem r1b : contains vypiska_r1 "30, если количество блоков от 70 до 120" = true := by decide +kernel

/-- 60 МРП при числе блоков менее 30. -/
theorem r4a : contains vypiska_r4 "60, если количество блоков менее 30" = true := by decide +kernel

/-- 80 МРП при числе блоков от 30 до 80. -/
theorem r4b : contains vypiska_r4 "80, если количество блоков от 30 до 80" = true := by decide +kernel

def mrp : Nat := 4325
/-- Ставка за блок в первые 36 месяцев (строка 1). -/
def st1 (n : Nat) : Nat := if n < 70 then 15 else 30
/-- Ставка за блок с 85-го месяца (строка 4, до 80 блоков). -/
def st4 (n : Nat) : Nat := if n < 30 then 60 else 80
def plata1 (n : Nat) : Nat := n * st1 n * mrp
def plata4 (n : Nat) : Nat := n * st4 n * mrp
theorem b69 : 69 * st1 69 = 1035 ∧ plata1 69 = 4476375 := by decide
theorem b70 : 70 * st1 70 = 2100 ∧ plata1 70 = 9082500 := by decide
/-- Один блок: +1 065 МРП = 4 606 125 тг. -/
theorem skachok : plata1 70 - plata1 69 = 4606125 ∧ 2100 - 1035 = 1065 := by decide
/-- Рост больше чем на 100 % (4 606 125 x 100 > 4 476 375 x 100). -/
theorem bolshe_100 : 4476375 < plata1 70 - plata1 69 := by decide
/-- Два участка по 29 блоков: 15 051 000 тг. -/
theorem dva29 : 2 * plata4 29 = 15051000 := by decide
/-- Одна лицензия на 58 блоков: 20 068 000 тг. -/
theorem odna58 : plata4 58 = 20068000 := by decide
/-- Дробление выгодно: две лицензии платят меньше одной на те же 58 блоков. -/
theorem droblenie : 2 * plata4 29 < plata4 58 := by decide
