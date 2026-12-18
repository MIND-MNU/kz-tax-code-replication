/-! Сертификат находки Н2-4-4 (реестр docs/v2/nahodki.md).
Норма: НК ст. 736 п. 4 пп. 1) (срок преференции по КПН: с 1 января года соглашения и не позднее десяти последовательных лет с 1 января следующего года) и п. 5 (срок инвестиционных преференций не более 10 лет).
Официальный текст: sources/nk/st_0736.txt
Утверждение: Соглашение 2026 года по новому производству: по пп. 1) п. 4 срок охватывает 2026-2036 (11 календарных лет), по п. 5 не более 10 лет: нормы противоречат на один год.
Данные: год соглашения 2026. -/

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

/-- Ст. 736 п. 4 пп. 1): начало с 1 января года соглашения, десять лет с 1 января следующего года. -/
def vypiska_p4 : String := "начинается с 1 января года, в котором заключено такое соглашение, и заканчивается не позднее десяти последовательных лет, которые исчисляются, начиная с 1 января года, следующего за годом"

/-- Ст. 736 п. 5: не более 10 лет. -/
def vypiska_p5 : String := "устанавливается в зависимости от стоимости проекта и вида осуществляемой деятельности по категориям инвестирования, но не более 10 лет"

/-- Срок начинается с года соглашения. -/
theorem nachalo_goda_soglasheniya : contains vypiska_p4 "с 1 января года, в котором заключено такое соглашение" = true := by decide +kernel

/-- Затем десять последовательных лет. -/
theorem desyat_posle : contains vypiska_p4 "десяти последовательных лет" = true := by decide +kernel

/-- П. 5: не более 10 лет. -/
theorem ne_bolee_10 : contains vypiska_p5 "не более 10 лет" = true := by decide +kernel

/-- Первый год: год соглашения. Последний: 10 лет, начиная с 1 января следующего года. -/
def pervyy : Nat := 2026
def posledniy : Nat := (pervyy + 1) + 10 - 1
/-- Последний год 2036. -/
theorem posledniy_2036 : posledniy = 2036 := by decide
/-- Число календарных лет 2026-2036: 11. -/
theorem odinnadcat : posledniy - pervyy + 1 = 11 := by decide
/-- П. 5 допускает не более 10: противоречие на 1 год. -/
theorem protivorechie : posledniy - pervyy + 1 > 10 := by decide
