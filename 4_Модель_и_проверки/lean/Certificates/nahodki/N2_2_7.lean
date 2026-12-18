/-! Сертификат находки Н2-2-7 (реестр см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 629 п. 2 строки 1.33 и 1.34 (волк, шакал: 0 МРП), ст. 632 п. 1 (коэффициент 10 для иностранных охотников).
Официальный текст: sources/nk2025_rus.txt (Налоговый кодекс РК № 214-VIII, редакция 2026, adilet.zan.kz, полный текст), строки 13213.
Утверждение: для волка и шакала плата 0 МРП и в промысловой, и в любительской колонках, значит у иностранного охотника тоже 0 x 10 = 0, а остальные виды для него дороже в 10 раз.
Данные: ставки строк 1.33 и 1.34 таблицы ст. 629 п. 2 (sources/nk/st_0629.txt, строки 143-148) равны 0 и 0; пример для другого вида: желтый суслик 0,025 МРП (строка 1.32). -/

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

/-- Коэффициент для иностранцев (дословно из официального файла). -/
def vypiska_k10 : String := "При расчете суммы платы для иностранных граждан при проведении охоты в Республике Казахстан к установленным ставкам применяется коэффициент, равный 10."

/-- Для иностранных граждан к ставкам применяется коэффициент 10. -/
theorem koef10 : contains vypiska_k10 "коэффициент, равный 10" = true := by decide +kernel
/-- Ставки таблицы (в тысячных МРП): волк 0 и шакал 0, суслик 25 (0,025). -/
def stavka_volk : Nat := 0
def stavka_suslik : Nat := 25
def inostranec (s : Nat) : Nat := s * 10
theorem volk : inostranec stavka_volk = 0 := by decide
theorem suslik : inostranec stavka_suslik = 250 := by decide
/-- Волк остаётся бесплатным даже при коэффициенте 10, а суслик дорожает в 10 раз. -/
theorem raznitsa : inostranec stavka_volk = stavka_volk ∧ inostranec stavka_suslik = 10 * stavka_suslik := by decide
