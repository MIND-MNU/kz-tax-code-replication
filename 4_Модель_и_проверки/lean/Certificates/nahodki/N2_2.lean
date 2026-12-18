/-! Сертификат находки Н2-2 (реестр docs/v2/nahodki.md).
Норма: НК ст. 565 п. 8 (поправочный коэффициент 0,7 для легковых при сроке эксплуатации свыше 10 до 20 лет включительно, 0,5 свыше 20 лет).
Официальный текст: sources/nk/st_0565.txt
Утверждение: Автомобиль 2000 куб. см: налог 16 475 тг при возрасте 10 лет и 11 532,5 тг при возрасте 11 лет: налог падает на 4 942,5 тг за один год возраста; при возрасте свыше 20 лет ещё на 0,2 доли (коэффициент 0,5).
Данные: МРП 4 325 тг; объём 2000 куб. см; налог до коэффициента 16 475 тг. -/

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

/-- Ст. 565 п. 8: свыше 10 до 20 лет, коэффициент 0,7. -/
def vypiska_k07 : String := "свыше 10 до 20 лет эксплуатации включительно – 0,7"

/-- Ст. 565 п. 8: свыше 20 лет, коэффициент 0,5. -/
def vypiska_k05 : String := "свыше 20 лет эксплуатации – 0,5"

/-- Коэффициент 0,7. -/
theorem sem_desyatyh : contains vypiska_k07 "0,7" = true := by decide +kernel

/-- Коэффициент 0,5. -/
theorem pyat_desyatyh : contains vypiska_k05 "0,5" = true := by decide +kernel

/-- Налог в половинах тенге: база 16 475 * 2 = 32 950, коэффициент в десятых: до 10 лет включительно 10, свыше 10 до 20 7, свыше 20 5. -/
def koef10 (vozrast : Nat) : Nat := if vozrast ≤ 10 then 10 else if vozrast ≤ 20 then 7 else 5
/-- Налог в сотых тенге: 16 475 тг * коэффициент / 10 * 100. -/
def nalog100 (vozrast : Nat) : Nat := 16475 * 100 * koef10 vozrast / 10
/-- 10 лет: 16 475 тг. -/
theorem v10 : nalog100 10 = 1647500 := by decide
/-- 11 лет: 11 532,5 тг. -/
theorem v11 : nalog100 11 = 1153250 := by decide
/-- Падение за один год возраста: 4 942,5 тг. -/
theorem padenie : nalog100 10 - nalog100 11 = 494250 := by decide
/-- Свыше 20 лет: 8 237,5 тг, ещё на 3 295 тг меньше. -/
theorem v21 : nalog100 21 = 823750 ∧ nalog100 20 - nalog100 21 = 329500 := by decide
