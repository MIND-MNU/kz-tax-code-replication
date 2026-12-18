/-! Сертификат находки Н3.6-5 (реестр docs/v3/nahodki.md).
Норма: НК ст. 726 ч. 1-2 (4 %, маслихат вправе менять ставку не более чем на 50 % в зависимости от вида деятельности и места нахождения объекта).
Официальный текст: sources/nk/st_0726.txt
Утверждение: При доходе 30 000 000 тг в год ставка 2 % (минимум -50 %), 4 % и 6 % (максимум +50 %) даёт 600 000, 1 200 000 и 1 800 000 тг; разница между регионами 1 200 000 тг, то есть 277 МРП (больше 1 МРП и 10 % налога).
Данные: Доход 30 000 000 тг; МРП 4 325 тг. -/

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

/-- Ст. 726 ч. 1-2: ставка 4 % и пределы местного изменения. -/
def vypiska_p726 : String := "ставки в размере 4 процентов. Местные представительные органы имеют право понижать или повышать размер ставки, установленной частью первой настоящей статьи, не более чем на 50 процентов в зависимости от вида деятельности и места нахождения объекта."

/-- Базовая ставка 4 процента. -/
theorem chetyre : contains vypiska_p726 "4 процентов" = true := by decide +kernel

/-- Изменение не более чем на 50 процентов. -/
theorem pyatdesyat : contains vypiska_p726 "не более чем на 50 процентов" = true := by decide +kernel

/-- Ставка зависит от места нахождения объекта. -/
theorem mesto : contains vypiska_p726 "места нахождения объекта" = true := by decide +kernel

def mrp : Nat := 4325
def nalog (d st_x10 : Nat) : Nat := d * st_x10 / 1000
/-- Ставка 2 % (20 в десятых долях процента): 600 000. -/
theorem s2 : nalog 30000000 20 = 600000 := by decide
theorem s4 : nalog 30000000 40 = 1200000 := by decide
theorem s6 : nalog 30000000 60 = 1800000 := by decide
/-- Границы: 4 % - 50 % от 4 % = 2 %; 4 % + 50 % = 6 %. -/
theorem granitsy : 40 - 40 * 50 / 100 = 20 ∧ 40 + 40 * 50 / 100 = 60 := by decide
/-- Разница 1 200 000 тг между самой низкой и самой высокой ставкой. -/
theorem raznica : nalog 30000000 60 - nalog 30000000 20 = 1200000 := by decide
/-- Это 277 МРП (277 x 4 325 = 1 197 972 < 1 200 000 < 278 x 4 325). -/
theorem v_mrp : 277 * mrp < 1200000 ∧ 1200000 < 278 * mrp := by decide
/-- Налог при высшей ставке втрое больше, чем при низшей. -/
theorem vtroe : nalog 30000000 60 = 3 * nalog 30000000 20 := by decide
