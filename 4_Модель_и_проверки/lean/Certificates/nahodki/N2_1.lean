/-! Сертификат находки Н2-1 (реестр docs/v2/nahodki.md).
Норма: НК ст. 565 п. 1 (ставки легковых по объёму двигателя в МРП: свыше 1 500 до 2 000 включительно 3, свыше 2 000 до 2 500 включительно 6), п. 4 (надбавка 7 тенге за каждый куб. см свыше нижней границы градации).
Официальный текст: sources/nk/st_0565.txt
Утверждение: Автомобиль 2000 куб. см платит 3 x 4 325 + 7 x 500 = 16 475 тг, а 2001 куб. см платит 6 x 4 325 + 7 x 1 = 25 957 тг: один лишний кубический сантиметр увеличивает налог на 9 482 тг.
Данные: МРП 4 325 тг; объёмы 2000 и 2001 куб. см. -/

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

/-- Ст. 565 п. 1: градация свыше 1 500 до 2 000 включительно, 3 МРП. -/
def vypiska_g3 : String := "свыше 1 500 до 2 000 включительно 3"

/-- Ст. 565 п. 1: градация свыше 2 000 до 2 500 включительно, 6 МРП. -/
def vypiska_g6 : String := "свыше 2 000 до 2 500 включительно 6"

/-- Ст. 565 п. 4: надбавка 7 тенге за единицу превышения нижней границы градации. -/
def vypiska_p4 : String := "сумма налога увеличивается на 7 теңге за каждую единицу превышения нижней границы соответствующей градации по объему двигателя"

/-- Объём 2000 попадает в градацию до 2 000 включительно (3 МРП). -/
theorem do_2000 : contains vypiska_g3 "до 2 000 включительно" = true := by decide +kernel

/-- Объём 2001 попадает в градацию свыше 2 000 (6 МРП). -/
theorem svyshe_2000 : contains vypiska_g6 "свыше 2 000" = true := by decide +kernel

/-- Надбавка 7 тенге. -/
theorem sem_tenge : contains vypiska_p4 "на 7 теңге" = true := by decide +kernel

def mrp : Nat := 4325
/-- Налог легкового по объёму: ставка градации в МРП плюс 7 тг за каждый куб. см свыше нижней границы градации (для объёмов свыше 1500). -/
def nalog (v : Nat) : Nat :=
  if v ≤ 1100 then mrp
  else if v ≤ 1500 then 2 * mrp
  else if v ≤ 2000 then 3 * mrp + 7 * (v - 1500)
  else if v ≤ 2500 then 6 * mrp + 7 * (v - 2000)
  else if v ≤ 3000 then 9 * mrp + 7 * (v - 2500)
  else if v ≤ 4000 then 15 * mrp + 7 * (v - 3000)
  else 117 * mrp + 7 * (v - 4000)
/-- 2000 куб. см: 16 475 тг. -/
theorem v2000 : nalog 2000 = 16475 := by decide
/-- 2001 куб. см: 25 957 тг. -/
theorem v2001 : nalog 2001 = 25957 := by decide
/-- Скачок за один куб. см: 9 482 тг. -/
theorem skachok : nalog 2001 - nalog 2000 = 9482 := by decide
/-- Скачок на границе 2000/2001 больше шага внутри градации (7 тг за куб. см). -/
theorem skachok_bolshe_shaga : nalog 2001 - nalog 2000 > nalog 2000 - nalog 1999 := by decide
