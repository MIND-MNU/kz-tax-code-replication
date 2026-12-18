/-! Сертификат находки Н3.7-14 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: НК ст. 755 п. 1 (налоговый режим соглашения о разделе продукции до 1 января 2009 года), ст. 722 (общие положения СНР на основе упрощённой декларации); приказ МФ РК № 695, пояснение к форме 200.00, п. 27 («в соответствии с пунктом 1 статьи 755») и п. 28 («в соответствии с пунктом 1 статьи 722»).
Официальный текст: sources/forms/formy_nalogovoy_otchetnosti_rus.txt (формы налоговой отчётности, п. 27 в строке 2974, п. 28 в строке 2988), sources/nk/st_0755.txt (ст. 755), sources/nk/st_0722.txt (ст. 722), НК РК 2025, источник adilet.zan.kz
Утверждение: п. 27 и п. 28 пояснения описывают одну форму 200.04 для контрактов, но ссылаются на разные статьи: п. 27 на ст. 755 п. 1 (режим соглашений о разделе продукции), п. 28 на ст. 722 п. 1 (общие положения упрощённого режима, о контрактах там ничего нет); числовой ставки в кодексе нет.
Данные: цифрового примера нет: ставка берётся из контракта. -/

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

/-- Пояснение к форме 200.00, п. 27 (дословно). -/
def vypiska_27 : String := "в соответствии с пунктом 1 статьи 755 Налогового кодекса (далее – контракты)"

/-- Пояснение к форме 200.00, п. 28 (дословно). -/
def vypiska_28 : String := "Форма 200.04 предназначена для исчисления социального налога налогоплательщиками, работающими по контрактам, заключенным с Республикой Казахстан в установленном законодательством порядке в соответствии с пунктом 1 статьи 722 Налогового кодекса (далее – контракты)"

/-- НК ст. 722, заголовок (дословно). -/
def vypiska_722 : String := "Статья 722. Общие положения"

/-- НК ст. 755 п. 1, начало (дословно). -/
def vypiska_755 : String := "1. Налоговый режим, определенный в соглашении (контракте) о разделе продукции, заключенном между Правительством Республики Казахстан или компетентным органом и недропользователем до 1 января 2009 года"

/-- П. 27 ссылается на ст. 755 п. 1. -/
theorem p27_755 : contains vypiska_27 "пунктом 1 статьи 755" = true := by decide +kernel
/-- П. 28 ссылается на ст. 722 п. 1. -/
theorem p28_722 : contains vypiska_28 "пунктом 1 статьи 722" = true := by decide +kernel
/-- Оба пункта вводят одно и то же понятие «контракты» (одна форма). -/
theorem odni_kontrakty : contains vypiska_27 "(далее – контракты)" = true ∧ contains vypiska_28 "(далее – контракты)" = true := by
  constructor <;> decide +kernel
/-- Ст. 755 п. 1 говорит о соглашении (контракте) о разделе продукции до 1 января 2009 года. -/
theorem st755_razdel : contains vypiska_755 "о разделе продукции" = true := by decide +kernel
/-- В п. 28 нет слов «разделе продукции»: основание, названное в п. 28, о контракте не говорит. -/
theorem p28_bez_kontrakta_v_st : contains vypiska_28 "разделе продукции" = false := by decide +kernel

/-- Ст. 722 озаглавлена «Общие положения». -/
theorem st722_obshchie : contains vypiska_722 "Общие положения" = true := by decide +kernel
/-- Ст. 722 целиком: слов «контракт» и «разделе продукции» (в любом регистре, на всём тексте статьи) нет. -/
-- 722: полный текст (1303 знаков) разрезан на 20 кусков с перекрытием 20 знаков; куски дословные из источника.
def vypiska_722_1 : String := "Статья 722. Общие положения 1. Специальный налоговый режим на"
def vypiska_722_2 : String := "й налоговый режим на основе упрощенной декларации устанавливает для налогоплательщиков,"
def vypiska_722_3 : String := " налогоплательщиков, применяющих данный режим, упрощенный порядок исчисления и уплаты"
def vypiska_722_4 : String := " исчисления и уплаты корпоративного или индивидуального подоходного налога, за исключением"
def vypiska_722_5 : String := "лога, за исключением налогов, удерживаемых у источника выплаты. Исчисление, уплата"
def vypiska_722_6 : String := ". Исчисление, уплата и представление налоговой отчетности по налогам и платежам в"
def vypiska_722_7 : String := "налогам и платежам в бюджет, не указанным в части первой настоящего пункта, производятся"
def vypiska_722_8 : String := "пункта, производятся в общеустановленном порядке. 2. Налогоплательщик, применяющий"
def vypiska_722_9 : String := "тельщик, применяющий специальный налоговый режим на основе упрощенной декларации,"
def vypiska_722_10 : String := "рощенной декларации, исполняет обязательство налогового агента по индивидуальному"
def vypiska_722_11 : String := "а по индивидуальному подоходному налогу с доходов, подлежащих налогообложению у источника"
def vypiska_722_12 : String := "бложению у источника выплаты, по исчислению, удержанию данного налога и его перечислению"
def vypiska_722_13 : String := "а и его перечислению в порядке и сроки, которые установлены главой 43 настоящего"
def vypiska_722_14 : String := "главой 43 настоящего Кодекса. 3. Налоговым и отчетным периодом для применения специального"
def vypiska_722_15 : String := "менения специального налогового режима на основе упрощенной декларации является полугодие."
def vypiska_722_16 : String := " является полугодие. 4. Налогоплательщики, применяющие специальный налоговый режим"
def vypiska_722_17 : String := "ьный налоговый режим на основе упрощенной декларации: 1) не являются плательщиками"
def vypiska_722_18 : String := "ляются плательщиками социального налога; 2) не являются плательщиками налога на добавленную"
def vypiska_722_19 : String := "алога на добавленную стоимость (за исключением налога на добавленную стоимость на"
def vypiska_722_20 : String := "вленную стоимость на импортируемые товары и налога на добавленную стоимость за нерезидента)."
theorem neg_722_1 : contains vypiska_722_1 "контракт" = false ∧ contains vypiska_722_1 "Контракт" = false ∧ contains vypiska_722_1 "разделе продукции" = false := by decide +kernel
theorem neg_722_2 : contains vypiska_722_2 "контракт" = false ∧ contains vypiska_722_2 "Контракт" = false ∧ contains vypiska_722_2 "разделе продукции" = false := by decide +kernel
theorem neg_722_3 : contains vypiska_722_3 "контракт" = false ∧ contains vypiska_722_3 "Контракт" = false ∧ contains vypiska_722_3 "разделе продукции" = false := by decide +kernel
theorem neg_722_4 : contains vypiska_722_4 "контракт" = false ∧ contains vypiska_722_4 "Контракт" = false ∧ contains vypiska_722_4 "разделе продукции" = false := by decide +kernel
theorem neg_722_5 : contains vypiska_722_5 "контракт" = false ∧ contains vypiska_722_5 "Контракт" = false ∧ contains vypiska_722_5 "разделе продукции" = false := by decide +kernel
theorem neg_722_6 : contains vypiska_722_6 "контракт" = false ∧ contains vypiska_722_6 "Контракт" = false ∧ contains vypiska_722_6 "разделе продукции" = false := by decide +kernel
theorem neg_722_7 : contains vypiska_722_7 "контракт" = false ∧ contains vypiska_722_7 "Контракт" = false ∧ contains vypiska_722_7 "разделе продукции" = false := by decide +kernel
theorem neg_722_8 : contains vypiska_722_8 "контракт" = false ∧ contains vypiska_722_8 "Контракт" = false ∧ contains vypiska_722_8 "разделе продукции" = false := by decide +kernel
theorem neg_722_9 : contains vypiska_722_9 "контракт" = false ∧ contains vypiska_722_9 "Контракт" = false ∧ contains vypiska_722_9 "разделе продукции" = false := by decide +kernel
theorem neg_722_10 : contains vypiska_722_10 "контракт" = false ∧ contains vypiska_722_10 "Контракт" = false ∧ contains vypiska_722_10 "разделе продукции" = false := by decide +kernel
theorem neg_722_11 : contains vypiska_722_11 "контракт" = false ∧ contains vypiska_722_11 "Контракт" = false ∧ contains vypiska_722_11 "разделе продукции" = false := by decide +kernel
theorem neg_722_12 : contains vypiska_722_12 "контракт" = false ∧ contains vypiska_722_12 "Контракт" = false ∧ contains vypiska_722_12 "разделе продукции" = false := by decide +kernel
theorem neg_722_13 : contains vypiska_722_13 "контракт" = false ∧ contains vypiska_722_13 "Контракт" = false ∧ contains vypiska_722_13 "разделе продукции" = false := by decide +kernel
theorem neg_722_14 : contains vypiska_722_14 "контракт" = false ∧ contains vypiska_722_14 "Контракт" = false ∧ contains vypiska_722_14 "разделе продукции" = false := by decide +kernel
theorem neg_722_15 : contains vypiska_722_15 "контракт" = false ∧ contains vypiska_722_15 "Контракт" = false ∧ contains vypiska_722_15 "разделе продукции" = false := by decide +kernel
theorem neg_722_16 : contains vypiska_722_16 "контракт" = false ∧ contains vypiska_722_16 "Контракт" = false ∧ contains vypiska_722_16 "разделе продукции" = false := by decide +kernel
theorem neg_722_17 : contains vypiska_722_17 "контракт" = false ∧ contains vypiska_722_17 "Контракт" = false ∧ contains vypiska_722_17 "разделе продукции" = false := by decide +kernel
theorem neg_722_18 : contains vypiska_722_18 "контракт" = false ∧ contains vypiska_722_18 "Контракт" = false ∧ contains vypiska_722_18 "разделе продукции" = false := by decide +kernel
theorem neg_722_19 : contains vypiska_722_19 "контракт" = false ∧ contains vypiska_722_19 "Контракт" = false ∧ contains vypiska_722_19 "разделе продукции" = false := by decide +kernel
theorem neg_722_20 : contains vypiska_722_20 "контракт" = false ∧ contains vypiska_722_20 "Контракт" = false ∧ contains vypiska_722_20 "разделе продукции" = false := by decide +kernel
