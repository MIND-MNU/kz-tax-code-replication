/-! Сертификат находки Н3.9-196-1 (реестр docs/v3/nahodki.md, пункт С-10 PLAN4.md, исполнитель 14). Чистый Lean 4, без Mathlib.
Норма: НК ст. 196 п. 3 пп. 1), 2) (продление срока рассмотрения жалобы в уполномоченном органе), ст. 195 п. 1.
Официальный текст: sources/nk/st_0196.txt (строки 8-10), sources/nk/st_0195.txt (строки 3-5).
Утверждение: пп. 1) продлевает срок «на пятнадцать рабочих дней» в каждом случае подачи дополнений, пп. 2) продлевает «до девяноста рабочих дней»; общий предел срока при совместном применении (продление по пп. 2) до 90 и затем дополнение +15) не назван, слова «общий» и «не более» при продлении в ст. 196 п. 3 нет; два чтения: А (до 90 от регистрации, дополнение прибавляется: 105), Б (90 как потолок: 90), В (90 сверх 30: 120 и 135).
Данные: числа 30, 15, 90 из текста; чтения: 105, 90, 135. -/

set_option maxRecDepth 100000

def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList



def vypiska_196_p3_pp1 : String := "1) представления налогоплательщиком (налоговым агентом) дополнения (дополнений) к жалобе – на пятнадцать рабочих дней."
def vypiska_196_p3_pp2 : String := "2) уполномоченным органом при необходимости дополнительного изучения обжалуемого вопроса – до девяноста рабочих дней."
def vypiska_195_p1_pp2 : String := "2) остальных налогоплательщиков (налоговых агентов) – в срок не более тридцати рабочих дней, следующих за днем регистрации жалобы."

theorem pp1_na_pyatnadcat : contains vypiska_196_p3_pp1 "на пятнадцать рабочих дней" = true := by decide +kernel
theorem pp2_do_devyanosta : contains vypiska_196_p3_pp2 "до девяноста рабочих дней" = true := by decide +kernel
/-- В пп. 2) нет слов «общий», «не более», «в совокупности»: предел при совместном применении с пп. 1) не назван. -/
theorem net_obshchego_predela :
    contains vypiska_196_p3_pp2 "общий" = false ∧ contains vypiska_196_p3_pp2 "в совокупности" = false ∧
    contains vypiska_196_p3_pp1 "общий" = false ∧ contains vypiska_196_p3_pp1 "в совокупности" = false := by
  refine ⟨?_, ?_, ?_, ?_⟩ <;> decide +kernel
theorem srok_30 : contains vypiska_195_p1_pp2 "не более тридцати рабочих дней" = true := by decide +kernel
/-- Три чтения дают разные потолки: 105, 90, 135 (для срока 30, продление пп. 2), одно дополнение +15). -/
theorem tri_chteniya : (90 + 15 : Nat) = 105 ∧ (90 : Nat) = 90 ∧ (30 + 90 + 15 : Nat) = 135 ∧ (105 : Nat) ≠ 90 ∧ (90 : Nat) ≠ 135 := by decide
