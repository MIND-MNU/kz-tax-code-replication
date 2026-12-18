/-! Сертификат находки Н-1 (реестр docs/nahodki.md).
Норма: НК ст. 403 (базовый налоговый вычет 30 МРП в месяц, за год не более 360 МРП); ст. 403 ч. 1-2.
Официальный текст: sources/nk/st_0403.txt
Утверждение: Годовой потолок 360 МРП ничего не ограничивает: 12 месяцев по 30 МРП дают ровно 360 МРП, при МРП 4 325 тг вычет за год 1 557 000 тг и при потолке, и без него.
Данные: МРП 2026 = 4 325 тг (sources/budget2026_rus.txt, ст. 7 пп. 4)); месяцев в году 12. -/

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

/-- Ст. 403: вычет 30 МРП за месяц и годовой потолок 360 МРП (дословно). -/
def vypiska_403 : String := "Базовый налоговый вычет составляет 30-кратный размер месячного расчетного показателя, действующего на 1 января соответствующего финансового года, применяемый за каждый календарный месяц. Общая сумма базового налогового вычета за календарный год не должна превышать 360-кратного размера месячного расчетного показателя"

/-- В выписке вычет в месяц 30 МРП. -/
theorem tridcat : contains vypiska_403 "30-кратный размер месячного расчетного показателя" = true := by decide +kernel

/-- В выписке годовой потолок 360 МРП. -/
theorem tolko_360 : contains vypiska_403 "360-кратного размера" = true := by decide +kernel

def mrp : Nat := 4325
def vychet_mes : Nat := 30 * mrp
def potolok : Nat := 360 * mrp
def vychet_god (mesyacev : Nat) : Nat := Nat.min (mesyacev * vychet_mes) potolok

/-- Вычет за месяц: 129 750 тг. -/
theorem mes_129750 : vychet_mes = 129750 := by decide
/-- Вычет за год при потолке 360 МРП: 1 557 000 тг. -/
theorem god_1557000 : vychet_god 12 = 1557000 := by decide
/-- Без потолка сумма за 12 месяцев та же: потолок ничего не ограничивает. -/
theorem potolok_ne_rabotaet : 12 * vychet_mes = potolok := by decide
/-- Для любого числа месяцев от 0 до 12 потолок не срабатывает (min равен сумме). -/
theorem potolok_nikogda : ∀ m : Fin 13, vychet_god m.val = m.val * vychet_mes := by decide
