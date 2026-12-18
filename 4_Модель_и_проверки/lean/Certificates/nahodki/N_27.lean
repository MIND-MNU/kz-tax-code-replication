/-! Сертификат находки Н-27 (реестр docs/nahodki.md).
Норма: НК ст. 331 п. 3 пп. 1) (от 3 до 10 работников с инвалидностью: уменьшение КПН на 50%) и пп. 2) (10 и более: на 100%).
Официальный текст: sources/nk/st_0331.txt
Утверждение: Значение 10 попадает в оба подпункта: при исчисленном КПН 10 000 000 тг по пп. 1) к уплате 5 000 000, по пп. 2) 0; при 9 работниках к уплате 5 000 000, при 11 работниках 0.
Данные: КПН исчисленный 10 000 000 тг. -/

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

/-- Ст. 331 п. 3 пп. 1). -/
def vypiska_p1 : String := "1) при численности от 3 до 10 работников, являющихся лицами с инвалидностью, производится уменьшение исчисленного корпоративного подоходного налога на 50 процентов;"

/-- Ст. 331 п. 3 пп. 2). -/
def vypiska_p2 : String := "2) при численности 10 работников, являющихся лицами с инвалидностью, и более, производится уменьшение исчисленного корпоративного подоходного налога на 100 процентов."

/-- Пп. 1) включает 10 («от 3 до 10»). -/
theorem ot3do10 : contains vypiska_p1 "от 3 до 10 работников" = true := by decide +kernel

/-- Пп. 2) включает 10 («10 и более»). -/
theorem desyat_i_bolee : contains vypiska_p2 "при численности 10 работников, являющихся лицами с инвалидностью, и более" = true := by decide +kernel

/-- Пп. 1): уменьшение на 50 процентов. -/
theorem pyat : contains vypiska_p1 "на 50 процентов" = true := by decide +kernel

/-- Пп. 2): уменьшение на 100 процентов. -/
theorem sto : contains vypiska_p2 "на 100 процентов" = true := by decide +kernel

def v_pp1 (n : Nat) : Bool := 3 ≤ n && n ≤ 10
def v_pp2 (n : Nat) : Bool := 10 ≤ n
/-- Значение 10 попадает в оба подпункта. -/
theorem desyat_v_oboih : v_pp1 10 = true ∧ v_pp2 10 = true := by decide
/-- Остальные значения от 3 до 20 попадают ровно в один подпункт, кроме 10. -/
theorem tolko_10_dvazhdy : ∀ n : Fin 21, (3 ≤ n.val → (v_pp1 n.val && v_pp2 n.val) = true → n.val = 10) := by decide
/-- К уплате при уменьшении на p процентов от 10 000 000. -/
def k_uplate (p : Nat) : Nat := 10000000 - 10000000 * p / 100
/-- По пп. 1) к уплате 5 000 000, по пп. 2) 0. -/
theorem raznica : k_uplate 50 = 5000000 ∧ k_uplate 100 = 0 := by decide
/-- При 9 работниках 5 000 000, при 11 работниках 0. -/
theorem devyat_i_odinnadcat : (if v_pp2 9 then k_uplate 100 else k_uplate 50) = 5000000 ∧ (if v_pp2 11 then k_uplate 100 else k_uplate 50) = 0 := by decide
