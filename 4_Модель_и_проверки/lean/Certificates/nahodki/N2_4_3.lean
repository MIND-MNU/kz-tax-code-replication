/-! Сертификат находки Н2-4-3 (реестр docs/v2/nahodki.md).
Норма: НК ст. 740 п. 2 (сумма уменьшения КПН по доходу от объектов интеллектуальной собственности = доход x коэффициент взаимосвязи).
Официальный текст: sources/nk/st_0740.txt
Утверждение: Доход от ИС 1 000 000 тг, K = 0,8: «сумма уменьшения» 800 000 тг, а исчисленный КПН по нему 200 000 тг: уменьшение налога больше самого налога, размерность суммы не совпадает с налогом.
Данные: развилка Р2-4-2 (формулы K в sources нет): вариант А (literal) уменьшение 800 000 тг, ограниченное налогом 200 000; вариант Б (по умолчанию) доход x K x ставка = 160 000. Доход 1 000 000 тг; K = 0,8; КПН 20%. -/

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

/-- Ст. 740 п. 2: сумма уменьшения КПН = доход x K. -/
def vypiska_p2 : String := "Сумма уменьшения корпоративного подоходного налога по доходу от объектов интеллектуальной собственности определяется как произведение суммы дохода от объектов интеллектуальной собственности, предусмотренной пунктом 1 настоящей статьи, и коэффициента взаимосвязи"

/-- Уменьшение равно произведению дохода (не налога) и коэффициента. -/
theorem proizvedenie : contains vypiska_p2 "определяется как произведение суммы дохода" = true := by decide +kernel

/-- Множитель: коэффициент взаимосвязи. -/
theorem koef : contains vypiska_p2 "коэффициента взаимосвязи" = true := by decide +kernel

/-- Сумма уменьшения: доход x K (K в десятых). -/
def umenshenie (dohod k10 : Nat) : Nat := dohod * k10 / 10
def kpn (dohod : Nat) : Nat := dohod * 20 / 100
/-- Уменьшение 800 000. -/
theorem umenshenie_800000 : umenshenie 1000000 8 = 800000 := by decide
/-- КПН с того же дохода 200 000. -/
theorem kpn_200000 : kpn 1000000 = 200000 := by decide
/-- Уменьшение больше налога в 4 раза. -/
theorem bolshe_naloga : umenshenie 1000000 8 = 4 * kpn 1000000 := by decide

/-- Р2-4-2 вариант Б: доход x K x ставка КПН = 160 000. -/
def umenshenie_B (dohod k10 : Nat) : Nat := dohod * k10 / 10 * 20 / 100
/-- Р2-4-2 вариант А: сумма в тенге дохода x K, ограниченная налогом по этому доходу. -/
def umenshenie_A (dohod k10 : Nat) : Nat := Nat.min (umenshenie dohod k10) (kpn dohod)
/-- Вариант Б: 160 000. -/
theorem R242_B : umenshenie_B 1000000 8 = 160000 := by decide
/-- Вариант А: буквальные 800 000, с ограничением налогом 200 000. -/
theorem R242_A : umenshenie 1000000 8 = 800000 ∧ umenshenie_A 1000000 8 = 200000 := by decide
/-- Только вариант Б не превышает налог без ограничения: 160 000 < 200 000 < 800 000. -/
theorem R242_poryadok : umenshenie_B 1000000 8 < kpn 1000000 ∧ kpn 1000000 < umenshenie 1000000 8 := by decide
