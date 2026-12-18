/-! Сертификат находки Н3.7-36 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib. Лазейка: недоплата при заполнении по форме.
Норма: НК ст. 729 п. 3 пп. 1), 2) (доход КФХ включает списание обязательств и безвозмездно полученное имущество), ст. 730 (ставка 0,5 %); форма 920.00, строка 920.00.001.
Официальный текст: sources/nk/st_0729.txt строки 4, 5, 6; sources/nk/st_0730.txt строка 2; sources/forms/formy_nalogovoy_otchetnosti_rus.txt (приказ с формами), строка 9527.
Утверждение: строка 920.00.001 формы называет только доход от реализации сельскохозяйственной продукции, дохода от списания обязательств в ней нет; КФХ с доходом 10 000 000 тг от списания обязательств по закону платит 50 000 тг, а при заполнении по форме 0: недоплата 50 000 тг (больше 1 МРП = 4 325), у КФХ с тем же доходом от реализации налог 50 000.
Данные: доход 10 000 000 тг, ставка 0,5 %, МРП 4 325 (sources/budget2026_rus.txt ст. 7). -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в rus_kaz_ne_ranee.lean). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

def vypiska_729_1 : String := "1) доход от списания обязательств;"
def vypiska_729_2 : String := "2) доход в виде безвозмездно полученного имущества (кроме благотворительной помощи)"
def vypiska_730 : String := "ставки в размере 0,5 процента."
def vypiska_forma : String := "в строке 920.00.001 указывается доход от реализации сельскохозяйственной продукции, продуктов переработки сельскохозяйственной продукции собственного производства"

/-- Ст. 729 п. 3 пп. 1): доход от списания обязательств. -/
theorem spisanie : contains vypiska_729_1 "доход от списания обязательств" = true := by decide +kernel
/-- Ст. 729 п. 3 пп. 2): безвозмездно полученное имущество. -/
theorem bezvozmezdnoe : contains vypiska_729_2 "безвозмездно полученного имущества" = true := by decide +kernel
/-- Ст. 730: ставка 0,5 процента. -/
theorem stavka_0_5 : contains vypiska_730 "0,5 процента" = true := by decide +kernel
/-- Строка 920.00.001 формы называет реализацию продукции собственного производства; списания обязательств в ней нет. -/
theorem forma_tolko_realizaciya : contains vypiska_forma "доход от реализации сельскохозяйственной продукции" = true ∧ contains vypiska_forma "списания обязательств" = false ∧ contains vypiska_forma "безвозмездно" = false := by decide +kernel

def nalog (dohod : Nat) : Nat := dohod * 5 / 1000
/-- Закон: со списания обязательств 10 000 000 налог 50 000 тг. -/
theorem po_zakonu : nalog 10000000 = 50000 := by decide
/-- По форме доход по п. 3 в строку не попадает: 0. Недоплата 50 000 тг, больше одного МРП. -/
theorem nedoplata : nalog 10000000 - nalog 0 = 50000 ∧ 4325 < 50000 := by decide
/-- У КФХ с доходом от реализации те же 10 000 000 налог 50 000: разница между двумя КФХ 50 000 тг. -/
theorem dva_kfh : nalog 10000000 - 0 = 50000 := by decide
