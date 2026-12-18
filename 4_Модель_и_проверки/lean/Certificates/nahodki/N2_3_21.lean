/-! Сертификат находки Н2.3-21 (реестр см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 316 п. 2 (показатель V2 для 2026 года определён двумя способами); развилка Р2-3-14.
Официальный текст: sources/nk/st_0316.txt (Налоговый кодекс РК, редакция 2026, adilet.zan.kz), строки 39, 51.
Утверждение: показатель V2 для 2026 года в ст. 316 определён дважды: как запасы на блоках с начатой добычей минус запасы блоков без добычи, и как запасы новых блоков плюс запасы блоков, включённых до 2026 года; в примере 130, 110 или 80 тыс. т.
Данные: новые блоки 100, блоки до 2026 года 30, блоки без добычи 20 (тыс. т). -/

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

/-- Первое определение (дословно из официального файла). -/
def vypiska_a : String := "за минусом физического объема готовых к добыче в предыдущих периодах запасов на участках (блоках) полигона, на которых на 31 декабря 2026 года не начата добыча."

/-- Второе определение (дословно из официального файла). -/
def vypiska_b : String := "плюс физический объем готовых к добыче запасов на блоках (участках полигона), стоимость которых была включена в состав группы в периоды, предшествующие 1 января 2026 года."

/-- Первое определение V2 для 2026 года: запасы на блоках с начатой добычей «за минусом» запасов прошлых периодов на блоках без добычи на 31.12.2026. -/
theorem pervoe : contains vypiska_a "за минусом физического объема готовых к добыче в предыдущих периодах запасов" = true := by decide +kernel
/-- Второе определение: запасы новых блоков «плюс» запасы блоков, включённых в группу до 1 января 2026 года; вычитания нет. -/
theorem vtoroe : contains vypiska_b "плюс физический объем готовых к добыче запасов на блоках" = true := by decide +kernel
theorem vtoroe_bez_minusa : contains vypiska_b "за минусом" = false := by decide +kernel
/-- Пример в тыс. т: новые блоки 100, блоки до 2026 года 30, блоки без добычи на 31.12.2026 из прошлых периодов 20. -/
def v2_pervoe (novye staryye bez : Nat) (starye_vhodyat : Bool) : Nat := (if starye_vhodyat then novye + staryye else novye) - bez
def v2_vtoroe (novye staryye : Nat) : Nat := novye + staryye
theorem p1_vhodyat : v2_pervoe 100 30 20 true = 110 := by decide
theorem p1_ne_vhodyat : v2_pervoe 100 30 20 false = 80 := by decide
theorem p2 : v2_vtoroe 100 30 = 130 := by decide
/-- Определения дают разные значения: 130 против 110 или 80; разница 20 или 50 тыс. т. -/
theorem raznitsa : v2_vtoroe 100 30 - v2_pervoe 100 30 20 true = 20 ∧ v2_vtoroe 100 30 - v2_pervoe 100 30 20 false = 50 := by decide
