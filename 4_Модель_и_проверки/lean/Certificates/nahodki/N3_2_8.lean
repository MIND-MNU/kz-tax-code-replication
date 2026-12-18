/-! Сертификат находки Н3.2-8 (реестр docs/v3/nahodki.md).
Норма: НК ст. 363 пп. 1) (шкала работника: 10 % до 8 500 МРП включительно, сверх порога 850 МРП + 15 %).
Официальный текст: sources/nk/st_0363.txt
Утверждение: Дефекта нет: у работника по найму шкала ИПН на пороге 8 500 МРП даёт излом, а не скачок: налог при доходе 8 500 МРП (36 762 500 тг) равен 3 676 250 тг, при доходе на один тенге больше 3 676 250 тг (прирост не более 1 тг), ставка на пороге меняется с 10 % на 15 %. Скачок у самозанятых на пределе 300 МРП (Н3.2-5). Распределение предельных ставок по 2 819 домохозяйствам (0,19; 0,371) в Lean не воспроизводится (модель).
Данные: МРП 4 325 тг; порог 8 500 МРП = 36 762 500 тг. -/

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

/-- Ст. 363 пп. 1): первые строки шкалы работника. -/
def vypiska_p1 : String := "до 8500-кратного месячного расчетного показателя* (включительно) 10 процентов 2 свыше 8500-кратного месячного расчетного показателя*"

/-- Нижняя ставка 10 процентов. -/
theorem p10 : contains vypiska_p1 "10 процентов" = true := by decide +kernel

/-- Порог 8 500 МРП. -/
theorem k8500 : contains vypiska_p1 "8500-кратного" = true := by decide +kernel

def mrp : Nat := 4325
def porog : Nat := 8500 * mrp
def nalog (d : Nat) : Nat := if d ≤ porog then d / 10 else 850 * mrp + (d - porog) * 15 / 100
theorem porog_znach : porog = 36762500 := by decide
theorem na_poroge : nalog porog = 3676250 := by decide
/-- Налог на пороге и на тенге выше отличается не больше чем на 1 тенге: нет скачка. -/
theorem net_skachka : nalog (porog + 1) - nalog porog ≤ 1 := by decide
/-- Ставка (прирост на 100 тенге) ниже порога 10, выше порога 15: излом. -/
theorem izlom : nalog (porog - 100) - nalog (porog - 200) = 10 ∧ nalog (porog + 200) - nalog (porog + 100) = 15 := by decide
/-- На любом доходе выше порога налог не убывает: монотонность без обрывов. -/
theorem monotonno (a b : Nat) (h : a ≤ b) (ha : porog < a) : nalog a ≤ nalog b := by
  unfold nalog
  have hb : porog < b := by omega
  simp only [Nat.not_le.mpr ha, Nat.not_le.mpr hb, if_false]
  omega
