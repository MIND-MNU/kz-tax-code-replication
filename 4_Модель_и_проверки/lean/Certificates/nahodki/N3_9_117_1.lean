/-! Сертификат находки Н3.9-117-1 (реестр docs/v3/nahodki.md, пункт С-10 PLAN4.md, исполнитель 12). Чистый Lean 4, без Mathlib.
Норма: НК ст. 117 п. 1 ч. 5, п. 2 ч. 2, п. 3 (приостановление представления налоговой отчётности).
Официальный текст: sources/nk/st_0117.txt (строки 8, 10-14).
Утверждение: п. 1 ч. 5 запрещает приостановление при наличии объектов налогообложения, а перечень оснований отказа в п. 3 (три основания) этого не содержит; п. 2 ч. 2 делает публикацию основанием для непредставления отчётности за весь период заявления.
Данные: число оснований отказа в п. 3: 3. -/

set_option maxRecDepth 100000

def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList



def vypiska_117_p1_ch5 : String := "При наличии объектов налогообложения представление налоговой отчетности налогоплательщика (налогового агента) не приостанавливается."
def vypiska_117_p2_ch2 : String := "Публикация на интернет-ресурсе уполномоченного органа сведений о приостановлении и (или) возобновлении представления налоговой отчетности является основанием для непредставления налоговой отчетности за период, указанный в налоговом заявлении или обращении местного исполнительного органа."
def vypiska_117_p3 : String := "3. Отказ в приостановлении представления налоговой отчетности налогоплательщика (налогового агента) принимается в случае:"
def vypiska_117_p3_pp1 : String := "1) наличия налоговой задолженности, задолженности по социальным платежам;"
def vypiska_117_p3_pp2 : String := "2) если налогоплательщик включен в реестр бездействующих налогоплательщиков;"
def vypiska_117_p3_pp3 : String := "3) наличия неисполненных уведомлений налогового органа."

theorem ch5_ne_priostanavlivaetsya : contains vypiska_117_p1_ch5 "не приостанавливается" = true := by decide +kernel
theorem publikaciya_osnovanie : contains vypiska_117_p2_ch2 "является основанием для непредставления налоговой отчетности" = true := by decide +kernel
/-- Ни в п. 3, ни в одном из трёх его подпунктов нет объектов налогообложения. -/
theorem net_obyekta_v_osnovaniyah :
    contains vypiska_117_p3 "объект" = false ∧ contains vypiska_117_p3_pp1 "объект" = false ∧
    contains vypiska_117_p3_pp2 "объект" = false ∧ contains vypiska_117_p3_pp3 "объект" = false := by
  refine ⟨?_, ?_, ?_, ?_⟩ <;> decide +kernel
theorem tri_osnovaniya : ([vypiska_117_p3_pp1, vypiska_117_p3_pp2, vypiska_117_p3_pp3].length : Nat) = 3 := by decide
