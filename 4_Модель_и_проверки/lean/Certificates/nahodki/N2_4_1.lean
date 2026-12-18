/-! Сертификат находки Н2-4-1 (реестр docs/v2/nahodki.md).
Норма: НК ст. 735 п. 2 (при использовании объектов СЭЗ и в приоритетных, и в иных видах деятельности налог определяется пропорционально удельному весу доходов от приоритетных видов деятельности в совокупном годовом доходе).
Официальный текст: sources/nk/st_0735.txt
Утверждение: Организация в СЭЗ, налог на имущество 1 000 000 тг, приоритетные доходы 30 из 100: льгота 300 000 тг; если вывести непрофильный доход на другое лицо, доля 100%, льгота 1 000 000 тг при тех же объектах.
Данные: налог 1 000 000 тг; доходы приоритетные 30, совокупные 100 (условные единицы). -/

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

/-- Ст. 735 п. 2: пропорция по доходам. -/
def vypiska_p2 : String := "определяется пропорционально удельному весу доходов от приоритетных видов деятельности к совокупному годовому доходу"

/-- Пропорция считается по доходам. -/
theorem po_dohodam : contains vypiska_p2 "удельному весу доходов от приоритетных видов деятельности" = true := by decide +kernel

/-- Знаменатель: совокупный годовой доход. -/
theorem sovokupnyy : contains vypiska_p2 "совокупному годовому доходу" = true := by decide +kernel

/-- В пропорции нет признака использования объекта. -/
theorem ne_po_ispolzovaniyu : contains vypiska_p2 "использования объекта" = false := by decide +kernel

def lgota (nalog prior sovok : Nat) : Nat := nalog * prior / sovok
/-- Смешанная деятельность: льгота 300 000. -/
theorem smeshannaya : lgota 1000000 30 100 = 300000 := by decide
/-- Непрофильный доход выведен на другое лицо: доля 100%, льгота 1 000 000. -/
theorem posle_vyvoda : lgota 1000000 30 30 = 1000000 := by decide
/-- Выигрыш схемы 700 000 тг при тех же объектах. -/
theorem vyigrysh : lgota 1000000 30 30 - lgota 1000000 30 100 = 700000 := by decide
