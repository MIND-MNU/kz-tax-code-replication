/-! Сертификат находки Н3.1-2 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: закон об ОСМС ст. 30 п. 6 пп. 1) и пп. 2) (отсылка к подпункту 5)), пп. 5) исключён Законом РК от 18.07.2025 № 215-VIII.
Официальный текст: sources/osms/st_0030.txt (закон об ОСМС, ст. 30, источник adilet.zan.kz), строки 14-18
Утверждение: подпункт 1) п. 6 ст. 30 исключает из своего правила лиц из подпунктов 2) и 5), подпункт 2) исключает лиц из подпункта 5), а подпункт 5) исключён с 01.01.2026: отсылка ведёт в пустой подпункт; действующих подпунктов 1), 2), 6), исключённых 3), 4), 5), на пустой 5) отсылок две.
Данные: номера подпунктов п. 6 ст. 30: 1-6; исключены 3, 4, 5. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в образце N3_8_6). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- ст. 30 п. 6 пп. 1), отсылка к подпунктам 2) и 5) (дословно). -/
def vypiska_pp1 : String := "(кроме лиц, указанных в подпунктах 2) и 5) настоящего пункта)"

/-- ст. 30 п. 6 пп. 2), отсылка к подпункту 5) (дословно). -/
def vypiska_pp2 : String := "(кроме лиц, указанных в подпункте 5) настоящего пункта)"

/-- ст. 30 п. 6 пп. 5), исключён (дословно). -/
def vypiska_pp5 : String := "5) исключен Законом РК от 18.07.2025 № 215-VIII"

/-- ст. 30 п. 6 пп. 3), исключён (дословно). -/
def vypiska_pp3 : String := "3) исключен Законом РК от 30.06.2017 № 80-VI"

/-- Подпункт 1) отсылает к подпунктам 2) и 5). -/
theorem pp1_otsylka : contains vypiska_pp1 "подпунктах 2) и 5)" = true := by decide +kernel
/-- Подпункт 2) отсылает к подпункту 5). -/
theorem pp2_otsylka : contains vypiska_pp2 "подпункте 5)" = true := by decide +kernel
/-- Подпункт 5) исключён Законом от 18.07.2025 № 215-VIII. -/
theorem pp5_isklyuchen : contains vypiska_pp5 "исключен Законом РК от 18.07.2025" = true := by decide +kernel
/-- Подпункты 3) и 4) исключены ещё в 2017 году (подпункт 3) здесь для примера). -/
theorem pp3_isklyuchen : contains vypiska_pp3 "исключен Законом РК от 30.06.2017" = true := by decide +kernel

/-- Номера подпунктов п. 6 ст. 30, которые не исключены (по тексту): 1, 2, 6. -/
def dejstvuyushchie : List Nat := [1, 2, 6]
/-- Подпункты, на которые отсылают пп. 1) и 2). -/
def otsylki : List Nat := [2, 5, 5]
/-- Подпункта 5) среди действующих нет: отсылка пп. 1) и пп. 2) ведёт в исключённый подпункт. -/
theorem otsylka_v_pustoj : (5 ∈ dejstvuyushchie) = False := by decide
/-- Две отсылки из трёх ведут на исключённый подпункт 5). -/
theorem dve_otsylki_na_5 : (otsylki.filter (fun x => x == 5)).length = 2 := by decide
/-- Подпункт 2) действует: отсылка на него осмысленна, на 5) нет. -/
theorem dva_est : (2 ∈ dejstvuyushchie) = True := by decide
