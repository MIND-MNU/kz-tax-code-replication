/-! Сертификат находки Н2-4-12 (реестр docs/v2/nahodki.md).
Норма: НК ст. 753 п. 5: условие по глубине верхней точки залежей «не выше 4500 метров» и нижней точки «5000 метров и ниже».
Официальный текст: sources/nk/st_0753.txt
Утверждение: Месторождение с верхней точкой 4600 и нижней 5200 м: по варианту А (глубина верхней точки не менее 4500) условие выполнено, по варианту Б (не более 4500) нет: направление слов «не выше» двусмысленно.
Данные: Глубина верхней точки 4 600 м, нижней 5 200 м; варианты А и Б развилки Р2-4-6. -/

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

/-- Ст. 753 п. 5: условие по глубине (дословно). -/
def vypiska_g : String := "не выше 4500 метров и нижней точки залежей углеводородов, указанной в горном отводе или контракте на добычу или разведку и добычу углеводородов при отсутствии горного отвода, 5000 метров и ниже"

/-- Слова «не выше 4500 метров». -/
theorem ne_vyshe : contains vypiska_g "не выше 4500 метров" = true := by decide +kernel

/-- Слова «5000 метров и ниже» для нижней точки. -/
theorem nizhe : contains vypiska_g "5000 метров и ниже" = true := by decide +kernel

/-- Вариант А: «не выше» = не мельче 4 500 м (глубина верхней точки не менее 4 500). -/
def var_A (verh niz : Nat) : Bool := decide (4500 ≤ verh) && decide (5000 ≤ niz)
/-- Вариант Б: «не выше» = не глубже 4 500 м. -/
def var_B (verh niz : Nat) : Bool := decide (verh ≤ 4500) && decide (5000 ≤ niz)
theorem a_da : var_A 4600 5200 = true := by decide
theorem b_net : var_B 4600 5200 = false := by decide
theorem raznye : var_A 4600 5200 ≠ var_B 4600 5200 := by decide
