/-! Сертификат смысловой отсылки (этап 11, Б3-102 п. 6, строка Н-30 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 491 п. 3: «товаров, предусмотренных подпунктами 8) – 10) пункта 1 статьи 208».
Куда ведёт текст: пп. 8)-10) ст. 208 п. 1 (в выписке все три подпункта дословно, sources/nk/st_0208.txt, строки 10-12).
Куда должна вести по смыслу: пп. 9), 10) (импортированные товары, товары модуля «Виртуальный склад»). Дефект: в пп. 8) слова «товар» нет, он о плательщике по актам во исполнение международных договоров.
Реестр: docs/nahodki.md (Н-30). Проверка компиляции: на Mac владельца (NEED_SOURCES.md). Файл написан вручную (замена выписки Б3-101, п. 6 Б3-102). -/

set_option maxRecDepth 100000

def pp8 : String := "8) налогоплательщик в случаях, предусмотренных нормативными правовыми актами Республики Казахстан, принятыми в целях реализации международных договоров, ратифицированных Республикой Казахстан;"
def pp9 : String := "9) налогоплательщик в случае реализации импортированных товаров;"
def pp10 : String := "10) налогоплательщик, реализующий товары, которые поступили к такому налогоплательщику и учтены при поступлении в модуле \"Виртуальный склад\" информационной системы электронных счетов-фактур."

/-- Выписка цели по тексту: пп. 8)-10) целиком. -/
def vypiska_celi_tekst : List String := [pp8, pp9, pp10]

/-- Вхождение иглы в стог как подсписок байтов UTF-8 (как в rus_kaz_ne_ranee.lean, Л3-2). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs

def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs

def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Подпункты 9) и 10) называют товары. -/
theorem pp9_pp10_o_tovarah : contains pp9 "товар" = true ∧ contains pp10 "товар" = true := by decide +kernel

/-- Дефект: пп. 8), входящий в диапазон 8)-10), не о товарах. -/
theorem pp8_ne_o_tovarah : contains pp8 "товар" = false := by decide +kernel

/-- Диапазон из трёх подпунктов содержит подпункт, не подходящий под слово «товары» в ст. 491 п. 3. -/
theorem v_diapazone_est_ne_tovar : ∃ p ∈ vypiska_celi_tekst, contains p "товар" = false := by
  refine ⟨pp8, ?_, ?_⟩
  · exact List.Mem.head _
  · exact pp8_ne_o_tovarah
