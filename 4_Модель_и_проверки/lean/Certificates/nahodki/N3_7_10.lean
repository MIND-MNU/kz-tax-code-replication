/-! Сертификат находки Н3.7-10 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: НК ст. 601 ч. 1 (физическое лицо по объектам в предпринимательской деятельности исчисляет налог «в порядке, определенном главами 64, 65 и 66» для ИП на упрощённой декларации); ст. 592 п. 1 (1,5% для юридических лиц), п. 2 пп. 1) (0,5% для индивидуальных предпринимателей).
Официальный текст: sources/nk/st_0601.txt (НК РК 2025, ст. 601, строка 2) и sources/nk/st_0592.txt (ст. 592, строки 2-4), источник adilet.zan.kz
Утверждение: слова «ставка» в ст. 601 нет, ставка выводится через слова «в порядке ... для индивидуальных предпринимателей»; ст. 592 п. 1 даёт 1,5% юридическим лицам, п. 2 пп. 1) даёт 0,5% индивидуальным предпринимателям; здание с базой 100 000 000 тг: 500 000 тг по ставке ИП против 1 500 000 по ставке юридических лиц, которая текстом для физического лица не подкреплена.
Данные: база 100 000 000 тг (ст. 591 п. 6). -/

set_option maxRecDepth 100000

/-- Вхождение строки по символам (Char): на длинных выписках UTF-8-байты в ядре Lean не помещаются в память. -/
def prefixC : List Char → List Char → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixC as bs
def containsC (needle : List Char) : List Char → Bool
  | [] => prefixC needle []
  | h :: hs => prefixC needle (h :: hs) || containsC needle hs
def contains (s t : String) : Bool := containsC t.toList s.toList

/-- НК ст. 601 ч. 1: «в порядке» для ИП (дословно). -/
def vypiska_601 : String := "в порядке, определенном главами 64, 65 и 66 настоящего Кодекса для индивидуальных предпринимателей"

/-- НК ст. 592 п. 1 (дословно). -/
def vypiska_592_1 : String := "1. Если иное не предусмотрено настоящей статьей, юридические лица исчисляют налог на имущество по ставке 1,5 процента к налоговой базе."

/-- НК ст. 592 п. 2 пп. 1) (дословно). -/
def vypiska_592_2 : String := "2. Налог на имущество по ставке 0,5 процента к налоговой базе исчисляют следующие плательщики: 1) индивидуальные предприниматели;"

/-- Ст. 601: порядок определён главами 64-66 «для индивидуальных предпринимателей». -/
theorem st601_ip : contains vypiska_601 "для индивидуальных предпринимателей" = true := by decide +kernel
/-- Ст. 592 п. 1: 1,5 процента для юридических лиц. -/
theorem st592_1 : contains vypiska_592_1 "юридические лица исчисляют налог на имущество по ставке 1,5 процента" = true := by decide +kernel
/-- Ст. 592 п. 2 пп. 1): 0,5 процента для индивидуальных предпринимателей. -/
theorem st592_2 : contains vypiska_592_2 "по ставке 0,5 процента" = true ∧ contains vypiska_592_2 "1) индивидуальные предприниматели" = true := by
  constructor <;> decide +kernel

/-- Налог в тенге: база x ставка в сотых долях процента / 10 000 (0,5% = 50, 1,5% = 150). -/
def nalog (baza stavka : Nat) : Nat := baza * stavka / 10000
/-- По ставке ИП 0,5%: 500 000 тг; по ставке юридических лиц 1,5%: 1 500 000 тг. -/
theorem summy : nalog 100000000 50 = 500000 ∧ nalog 100000000 150 = 1500000 := by decide
/-- Разница 1 000 000 тг: ставка юридических лиц втрое выше. -/
theorem raznitsa : nalog 100000000 150 - nalog 100000000 50 = 1000000 ∧ nalog 100000000 150 = 3 * nalog 100000000 50 := by decide

/-- Ст. 601 целиком: слов «ставк» (ставка, ставки) нет, ставка названа не прямо. -/
-- 601: полный текст (1258 знаков) разрезан на 20 кусков с перекрытием 20 знаков; куски дословные из источника.
def vypiska_601_1 : String := "Статья 601. Исчисление и уплата налога в отдельных случаях По"
def vypiska_601_2 : String := "отдельных случаях По объектам обложения, используемым (подлежащим использованию)"
def vypiska_601_3 : String := "жащим использованию) в предпринимательской деятельности (в деятельности, связанной"
def vypiska_601_4 : String := "тельности, связанной с частной практикой), физическое лицо, в том числе лицо, занимающееся"
def vypiska_601_5 : String := "е лицо, занимающееся частной практикой, исчисляет и уплачивает налог на имущество"
def vypiska_601_6 : String := "т налог на имущество и представляет налоговую отчетность по данному виду налога в"
def vypiska_601_7 : String := "анному виду налога в порядке, определенном главами 64, 65 и 66 настоящего Кодекса"
def vypiska_601_8 : String := "6 настоящего Кодекса для индивидуальных предпринимателей, применяющих специальный"
def vypiska_601_9 : String := "меняющих специальный налоговый режим на основе упрощенной декларации. Налоговая база"
def vypiska_601_10 : String := "ации. Налоговая база по объектам обложения, указанным в подпункте 1) статьи 599 настоящего"
def vypiska_601_11 : String := "татьи 599 настоящего Кодекса, определяется в соответствии с пунктом 6 статьи 591"
def vypiska_601_12 : String := "пунктом 6 статьи 591 настоящего Кодекса. При этом для целей настоящей главы объектами"
def vypiska_601_13 : String := "ящей главы объектами обложения, используемыми (подлежащими использованию) в предпринимательской"
def vypiska_601_14 : String := " предпринимательской деятельности, не признаются жилище и другие объекты, налоговая"
def vypiska_601_15 : String := "е объекты, налоговая база по которым определяется в соответствии со статьей 600 настоящего"
def vypiska_601_16 : String := "атьей 600 настоящего Кодекса, и исчисление налога производится налоговыми органами,"
def vypiska_601_17 : String := "налоговыми органами, а также земельный участок, занятый таким жилищем и другими объектами,"
def vypiska_601_18 : String := "и другими объектами, при соблюдении условий, что такие жилище и другие объекты предоставлены"
def vypiska_601_19 : String := "бъекты предоставлены в аренду (пользование) исключительно для целей проживания и"
def vypiska_601_20 : String := "я целей проживания и не выведены из жилого фонда."
theorem neg_601_1 : contains vypiska_601_1 "ставк" = false ∧ contains vypiska_601_1 "Ставк" = false := by decide +kernel
theorem neg_601_2 : contains vypiska_601_2 "ставк" = false ∧ contains vypiska_601_2 "Ставк" = false := by decide +kernel
theorem neg_601_3 : contains vypiska_601_3 "ставк" = false ∧ contains vypiska_601_3 "Ставк" = false := by decide +kernel
theorem neg_601_4 : contains vypiska_601_4 "ставк" = false ∧ contains vypiska_601_4 "Ставк" = false := by decide +kernel
theorem neg_601_5 : contains vypiska_601_5 "ставк" = false ∧ contains vypiska_601_5 "Ставк" = false := by decide +kernel
theorem neg_601_6 : contains vypiska_601_6 "ставк" = false ∧ contains vypiska_601_6 "Ставк" = false := by decide +kernel
theorem neg_601_7 : contains vypiska_601_7 "ставк" = false ∧ contains vypiska_601_7 "Ставк" = false := by decide +kernel
theorem neg_601_8 : contains vypiska_601_8 "ставк" = false ∧ contains vypiska_601_8 "Ставк" = false := by decide +kernel
theorem neg_601_9 : contains vypiska_601_9 "ставк" = false ∧ contains vypiska_601_9 "Ставк" = false := by decide +kernel
theorem neg_601_10 : contains vypiska_601_10 "ставк" = false ∧ contains vypiska_601_10 "Ставк" = false := by decide +kernel
theorem neg_601_11 : contains vypiska_601_11 "ставк" = false ∧ contains vypiska_601_11 "Ставк" = false := by decide +kernel
theorem neg_601_12 : contains vypiska_601_12 "ставк" = false ∧ contains vypiska_601_12 "Ставк" = false := by decide +kernel
theorem neg_601_13 : contains vypiska_601_13 "ставк" = false ∧ contains vypiska_601_13 "Ставк" = false := by decide +kernel
theorem neg_601_14 : contains vypiska_601_14 "ставк" = false ∧ contains vypiska_601_14 "Ставк" = false := by decide +kernel
theorem neg_601_15 : contains vypiska_601_15 "ставк" = false ∧ contains vypiska_601_15 "Ставк" = false := by decide +kernel
theorem neg_601_16 : contains vypiska_601_16 "ставк" = false ∧ contains vypiska_601_16 "Ставк" = false := by decide +kernel
theorem neg_601_17 : contains vypiska_601_17 "ставк" = false ∧ contains vypiska_601_17 "Ставк" = false := by decide +kernel
theorem neg_601_18 : contains vypiska_601_18 "ставк" = false ∧ contains vypiska_601_18 "Ставк" = false := by decide +kernel
theorem neg_601_19 : contains vypiska_601_19 "ставк" = false ∧ contains vypiska_601_19 "Ставк" = false := by decide +kernel
theorem neg_601_20 : contains vypiska_601_20 "ставк" = false ∧ contains vypiska_601_20 "Ставк" = false := by decide +kernel
