/-! Сертификат находки Н3.7-3 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: НК ст. 345 п. 1 (КПН к уплате: исчисленный минус зачёт по ст. 346 минус удержанный у источника), п. 4 (положительная разница удержанного у источника и исчисленного переносится); форма 100.00 строка 100.01.057.
Официальный текст: sources/nk/st_0345.txt строки 2-11 (п. 1 целиком), 7, 9, 22; sources/forms/formy_nalogovoy_otchetnosti_rus.txt (приказ с формами), строка 285.
Утверждение: ст. 345 п. 1 строит налог разностью без оговорки о нуле, форма 100.01.057 при отрицательной разнице «указывает ноль»; п. 4 переносит только положительную разницу удержанного у источника, для зачёта иностранного налога по ст. 346 переноса нет. Налогооблагаемый доход 100, ставка 20 %, удержано у источника 30: разность 20 - 30 = -10, форма 0 и перенос 10 (по п. 4); иностранный доход 100 (не освобождённый и не уменьшаемый по ст. 255, из одного государства) с налогом 35 за рубежом, внутренний убыток -100: если предел зачёта по ст. 346 п. 3 ч. 2 пп. 3) считается без учёта внутреннего убытка (налог РК с иностранного дохода 100 по ставке 20 %), зачёт min(35, 20) = 20, форма 0, остаток 20 без переноса; если с учётом убытка (налог РК 0), зачёт 0 и остатка нет (развилка Р3.7-1).
Данные: доход 100, ставка 20 %, удержано 30, зачёт 35 (числа реестра находки; поправка модели В3-93 п. 3 учтена в реестре). -/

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

def vypiska_345_a : String := "сумма корпоративного подоходного налога, на которую осуществляется зачет в соответствии со статьей 346 настоящего Кодекс"
def vypiska_345_b : String := "сумма корпоративного подоходного налога, удержанного в налоговом периоде у источника выплаты в соответствии со статьей 3"
def vypiska_345_4 : String := "Положительная разница между суммой корпоративного подоходного налога, удержанного у источника выплаты, и суммой исчисленного корпоративного подоходного налога в соответствии с пунктом 1 настоящей статьи, подлежащего уплате в бюджет, переносится"
def vypiska_forma : String := "Определяется как разница строк 100.01.056, 100.01.057 I, 100.01.057 II, 100.01.057 III, 100.01.057 IV, 100.01.057 V. Если полученная разница меньше ноля, то в строке 100.01.057 указывается ноль"

/-- Ст. 345 п. 4: переносится положительная разница удержанного у источника над исчисленным. -/
theorem st345_4 : contains vypiska_345_4 "переносится" = true := by decide +kernel
/-- Форма 100.01.057: если разница меньше ноля, указывается ноль. -/
theorem forma_nol : contains vypiska_forma "указывается ноль" = true := by decide +kernel

/-- Исчислено (знаковая разность в Int) и показатель формы (не меньше нуля). -/
def raznost (nalog uderzhano : Int) : Int := nalog - uderzhano
def po_forme (nalog uderzhano : Int) : Int := max 0 (raznost nalog uderzhano)
def perenos (nalog uderzhano : Int) : Int := max 0 (uderzhano - nalog)
/-- Доход 100, ставка 20 %: налог 20, удержано 30: разность -10, форма 0, перенос 10. -/
theorem pervyj_primer : raznost 20 30 = -10 ∧ po_forme 20 30 = 0 ∧ perenos 20 30 = 10 := by decide
/-- Зачёт иностранного налога: налог РК с иностранного дохода 20, уплачено 35: зачёт min(35, 20) = 20; внутренний убыток дал налог 0 - 20 = -20, форма 0, перенос по ст. 345 п. 4 не про зачёт: остаток 20 теряется. -/
theorem vtoroj_primer : min (35 : Int) 20 = 20 ∧ raznost 0 20 = -20 ∧ po_forme 0 20 = 0 := by decide

/-- Ст. 345 п. 1: «статьей 346» и «удержанного ... у источника выплаты» (выписки строк 7, 9). -/
theorem st345_1 : contains vypiska_345_a "статьей 346" = true ∧ contains vypiska_345_b "удержанного в налоговом периоде у источника выплаты" = true := by decide +kernel
/-- Ст. 345 п. 1 целиком: в пункте нет слов «ноль» и «нуль» (проверка по всему пункту кусками). -/
-- 345p1: полный текст (1205 знаков) разрезан на 19 кусков с перекрытием 20 знаков; куски дословные из источника.
def vypiska_345p1_1 : String := "1. Корпоративный подоходный налог, за исключением корпоративного"
def vypiska_345p1_2 : String := "ением корпоративного подоходного налога на чистый доход и корпоративного подоходного"
def vypiska_345p1_3 : String := "ативного подоходного налога, удерживаемого у источника выплаты, исчисляется за налоговый"
def vypiska_345p1_4 : String := "сляется за налоговый период в следующем порядке: сумма исчисленного корпоративного"
def vypiska_345p1_5 : String := "нного корпоративного подоходного налога налогоплательщиком, полученная сложением"
def vypiska_345p1_6 : String := "полученная сложением сумм исчисленного корпоративного подоходного налога от налогооблагаемого"
def vypiska_345p1_7 : String := "от налогооблагаемого дохода по каждому виду деятельности в соответствии с пунктом"
def vypiska_345p1_8 : String := "ответствии с пунктом 2 настоящей статьи, плюс сумма исчисленного корпоративного подоходного"
def vypiska_345p1_9 : String := "ативного подоходного налога с облагаемого дохода контролируемых иностранных компаний"
def vypiska_345p1_10 : String := "иностранных компаний и постоянных учреждений контролируемых иностранных компаний"
def vypiska_345p1_11 : String := "иностранных компаний в соответствии с пунктом 3 настоящей статьи минус сумма корпоративного"
def vypiska_345p1_12 : String := "сумма корпоративного подоходного налога, на которую осуществляется зачет в соответствии"
def vypiska_345p1_13 : String := "зачет в соответствии со статьей 346 настоящего Кодекса, минус сумма корпоративного"
def vypiska_345p1_14 : String := "сумма корпоративного подоходного налога, удержанного в налоговом периоде у источника"
def vypiska_345p1_15 : String := " периоде у источника выплаты в соответствии со статьей 352 настоящего Кодекса при"
def vypiska_345p1_16 : String := "стоящего Кодекса при наличии документов, подтверждающих удержание налога, минус сумма"
def vypiska_345p1_17 : String := " налога, минус сумма корпоративного подоходного налога, удержанного у источника выплаты"
def vypiska_345p1_18 : String := " у источника выплаты с дохода, перенесенная из предыдущих налоговых периодов в соответствии"
def vypiska_345p1_19 : String := "иодов в соответствии с пунктом 4 настоящей статьи."
theorem neg_345p1_1 : contains vypiska_345p1_1 "ноль" = false ∧ contains vypiska_345p1_1 "нуль" = false := by decide +kernel
theorem neg_345p1_2 : contains vypiska_345p1_2 "ноль" = false ∧ contains vypiska_345p1_2 "нуль" = false := by decide +kernel
theorem neg_345p1_3 : contains vypiska_345p1_3 "ноль" = false ∧ contains vypiska_345p1_3 "нуль" = false := by decide +kernel
theorem neg_345p1_4 : contains vypiska_345p1_4 "ноль" = false ∧ contains vypiska_345p1_4 "нуль" = false := by decide +kernel
theorem neg_345p1_5 : contains vypiska_345p1_5 "ноль" = false ∧ contains vypiska_345p1_5 "нуль" = false := by decide +kernel
theorem neg_345p1_6 : contains vypiska_345p1_6 "ноль" = false ∧ contains vypiska_345p1_6 "нуль" = false := by decide +kernel
theorem neg_345p1_7 : contains vypiska_345p1_7 "ноль" = false ∧ contains vypiska_345p1_7 "нуль" = false := by decide +kernel
theorem neg_345p1_8 : contains vypiska_345p1_8 "ноль" = false ∧ contains vypiska_345p1_8 "нуль" = false := by decide +kernel
theorem neg_345p1_9 : contains vypiska_345p1_9 "ноль" = false ∧ contains vypiska_345p1_9 "нуль" = false := by decide +kernel
theorem neg_345p1_10 : contains vypiska_345p1_10 "ноль" = false ∧ contains vypiska_345p1_10 "нуль" = false := by decide +kernel
theorem neg_345p1_11 : contains vypiska_345p1_11 "ноль" = false ∧ contains vypiska_345p1_11 "нуль" = false := by decide +kernel
theorem neg_345p1_12 : contains vypiska_345p1_12 "ноль" = false ∧ contains vypiska_345p1_12 "нуль" = false := by decide +kernel
theorem neg_345p1_13 : contains vypiska_345p1_13 "ноль" = false ∧ contains vypiska_345p1_13 "нуль" = false := by decide +kernel
theorem neg_345p1_14 : contains vypiska_345p1_14 "ноль" = false ∧ contains vypiska_345p1_14 "нуль" = false := by decide +kernel
theorem neg_345p1_15 : contains vypiska_345p1_15 "ноль" = false ∧ contains vypiska_345p1_15 "нуль" = false := by decide +kernel
theorem neg_345p1_16 : contains vypiska_345p1_16 "ноль" = false ∧ contains vypiska_345p1_16 "нуль" = false := by decide +kernel
theorem neg_345p1_17 : contains vypiska_345p1_17 "ноль" = false ∧ contains vypiska_345p1_17 "нуль" = false := by decide +kernel
theorem neg_345p1_18 : contains vypiska_345p1_18 "ноль" = false ∧ contains vypiska_345p1_18 "нуль" = false := by decide +kernel
theorem neg_345p1_19 : contains vypiska_345p1_19 "ноль" = false ∧ contains vypiska_345p1_19 "нуль" = false := by decide +kernel
