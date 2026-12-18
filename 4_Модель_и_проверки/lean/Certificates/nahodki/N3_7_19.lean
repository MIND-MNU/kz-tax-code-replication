/-! Сертификат находки Н3.7-19 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: приказ МФ РК № 695, пояснение к форме 220.00, п. 21 (ставка «ИПН, установленная в статье 357»; строка 220.01.057 «в соответствии со статьей 345»); НК ст. 357 (ставки КПН), ст. 345 (исчисление КПН), ст. 363 пп. 4) (ставки ИПН ИП на ОУР).
Официальный текст: sources/forms/formy_nalogovoy_otchetnosti_rus.txt (формы налоговой отчётности, п. 21 к форме 220.00, строки 3471-3491, форма 100.00 строка 291), sources/nk/st_0357.txt (ст. 357), sources/nk/st_0345.txt (ст. 345), sources/nk/st_0363.txt (ст. 363), sources/nk/st_0690.txt, sources/nk/st_0691.txt; НК РК 2025, источник adilet.zan.kz
Утверждение: в форме 220.00 для ИПН ИП четыре отсылки ведут в статьи о КПН (уточнение перепроверки 10.12.2026: не три, как в реестре): ст. 357 (ставки КПН), ст. 345 (исчисление КПН, дважды: 220.01.057 и 220.01.057 IV) и в строке 220.01.057 V «в соответствии со статьей 690 и 691» (КПН юридического лица - нерезидента; строка скопирована из 100.01.057 V формы КПН 100.00), а ставки ИПН ИП на ОУР в ст. 363 пп. 4); ИП с облагаемым доходом 5 000 000 тг: ИПН 10% = 500 000 тг по ст. 363, ст. 357 для ИПН ставки не даёт.
Данные: облагаемый доход 5 000 000 тг, ставка первого шага шкалы 10% (ст. 363 пп. 4)). -/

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

/-- Форма 220.00, п. 21: «ставка ИПН ... в статье 357» (дословно). -/
def vypiska_220_357 : String := "по ставке ИПН, установленной в статье 357 Налогового кодекса"

/-- Форма 220.00, строка 220.01.057 (дословно). -/
def vypiska_220_345 : String := "в строке 220.01.057 указывается исчисленная сумма ИПН за налоговый период в соответствии со статьей 345 Налогового кодекса"

/-- НК ст. 357 п. 1: КПН (дословно). -/
def vypiska_357 : String := "1. Корпоративный подоходный налог исчисляется по следующим ставкам"

/-- НК ст. 345, заголовок (дословно). -/
def vypiska_345 : String := "Статья 345. Исчисление суммы корпоративного подоходного налога"

/-- НК ст. 363 пп. 4): ставки ИПН ИП на ОУР (дословно). -/
def vypiska_363 : String := "4) облагаемый доход индивидуального предпринимателя, крестьянского или фермерского хозяйства, применяющего общеустановленный порядок налогообложения"

/-- Форма 220.00 называет «ставку ИПН, установленную в статье 357». -/
theorem forma_357 : contains vypiska_220_357 "ставке ИПН, установленной в статье 357" = true := by decide +kernel
/-- Форма 220.00 относит исчисление ИПН к статье 345. -/
theorem forma_345 : contains vypiska_220_345 "исчисленная сумма ИПН" = true ∧ contains vypiska_220_345 "статьей 345" = true := by
  constructor <;> decide +kernel
/-- Ст. 357 п. 1 устанавливает ставки корпоративного подоходного налога. -/
theorem st357_kpn : contains vypiska_357 "Корпоративный подоходный налог" = true := by decide +kernel
/-- Ст. 345 озаглавлена как исчисление корпоративного подоходного налога. -/
theorem st345_kpn : contains vypiska_345 "корпоративного подоходного налога" = true := by decide +kernel
/-- Ставки ИПН ИП на ОУР в ст. 363 пп. 4). -/
theorem st363_ip : contains vypiska_363 "индивидуального предпринимателя" = true ∧ contains vypiska_363 "общеустановленный порядок налогообложения" = true := by
  constructor <;> decide +kernel

/-- Форма 220.00, строка 220.01.057 V, и источник копии 100.01.057 V (дословно, строки 3491 и 291). -/
def vypiska_220_057_v : String := "в строке 220.01.057 V указывается сумма ИПН, удержанного у источника выплаты дохода в соответствии со статьей 690 и 691 Налогового кодекса"
def vypiska_100_057_v : String := "в строке 100.01.057 V указывается сумма КПН, удержанного у источника выплаты дохода в соответствии со статьей 690 и 691 Налогового кодекса"
/-- Ст. 690 п. 1 (дословно, фрагмент): КПН юридического лица - нерезидента. -/
def vypiska_690 : String := "Налоговый агент производит исчисление, удержание и перечисление корпоративного подоходного налога по ставке 20 процентов без осуществления вычетов при выплате юридическому лицу – нерезиденту"
/-- Перепроверка 10.12.2026: четвёртая отсылка формы ИПН ИП ведёт к ст. 690 и 691 (КПН нерезидента). -/
theorem chetvertaya_otsylka : contains vypiska_220_057_v "сумма ИПН" = true ∧ contains vypiska_220_057_v "статьей 690 и 691" = true ∧ contains vypiska_100_057_v "сумма КПН" = true ∧ contains vypiska_690 "корпоративного подоходного налога" = true := by decide +kernel

/-- ИПН ИП: 10% от облагаемого дохода 5 000 000 = 500 000 (ст. 363 пп. 4), первый шаг шкалы). -/
theorem ipn_ip : 5000000 * 10 / 100 = 500000 := by decide

/-- Ст. 357 целиком: слов «индивидуальный/индивидуальн» (ИПН) нет, ставок ИПН в ней нет. -/
-- 357: полный текст (2896 знаков) разрезан на 45 кусков с перекрытием 20 знаков; куски дословные из источника.
def vypiska_357_1 : String := "Статья 357. Ставки налога 1. Корпоративный подоходный налог исчисляется"
def vypiska_357_2 : String := "ый налог исчисляется по следующим ставкам в зависимости от объекта обложения: 1)"
def vypiska_357_3 : String := "бъекта обложения: 1) налогооблагаемый доход для исчисления налога – ставки, установленные"
def vypiska_357_4 : String := "тавки, установленные пунктом 2 настоящей статьи; 2) доходы, облагаемые у источника"
def vypiska_357_5 : String := "лагаемые у источника выплаты, за исключением доходов нерезидентов из источников в"
def vypiska_357_6 : String := "нтов из источников в Республике Казахстан, – 15 процентов; 3) доходы нерезидентов"
def vypiska_357_7 : String := " доходы нерезидентов из источников в Республике Казахстан – ставки, установленные"
def vypiska_357_8 : String := "тавки, установленные статьей 682 настоящего Кодекса; 4) чистый доход юридического"
def vypiska_357_9 : String := "й доход юридического лица – нерезидента, осуществляющего деятельность в Республике"
def vypiska_357_10 : String := "льность в Республике Казахстан через постоянное учреждение, – 15 процентов; 5) облагаемый"
def vypiska_357_11 : String := "ентов; 5) облагаемый доход контролируемых иностранных компаний и постоянных учреждений"
def vypiska_357_12 : String := "остоянных учреждений контролируемых иностранных компаний – 20 процентов. 2. К налогооблагаемому"
def vypiska_357_13 : String := " К налогооблагаемому доходу для исчисления налога применяются следующие ставки корпоративного"
def vypiska_357_14 : String := "тавки корпоративного подоходного налога по видам деятельности: 1) от деятельности"
def vypiska_357_15 : String := ": 1) от деятельности по производству сельскохозяйственной продукции, продукции аквакультуры"
def vypiska_357_16 : String := "одукции аквакультуры (рыбоводства), а также переработке указанной продукции собственного"
def vypiska_357_17 : String := "одукции собственного производства и реализации продуктов такой переработки, полученному"
def vypiska_357_18 : String := "работки, полученному юридическими лицами – производителями сельскохозяйственной продукции,"
def vypiska_357_19 : String := "йственной продукции, продукции аквакультуры (рыбоводства), – 3 процента; 2) от деятельности"
def vypiska_357_20 : String := "; 2) от деятельности сельскохозяйственных кооперативов, кроме соответствующих подпункту"
def vypiska_357_21 : String := "етствующих подпункту 1) настоящего пункта, – 6 процентов; 3) от деятельности организаций,"
def vypiska_357_22 : String := "льности организаций, осуществляющих деятельность в социальной сфере, кроме применяющих"
def vypiska_357_23 : String := "е, кроме применяющих статью 330 настоящего Кодекса, – 5 процентов за налоговый период"
def vypiska_357_24 : String := " за налоговый период с 1 января 2026 года по 31 декабря 2026 года, с 1 января 2027"
def vypiska_357_25 : String := "ода, с 1 января 2027 года – 10 процентов; 4) от следующих видов деятельности – 25"
def vypiska_357_26 : String := "ов деятельности – 25 процентов: банковской деятельности, осуществляемой банками второго"
def vypiska_357_27 : String := "емой банками второго уровня, за исключением налогооблагаемого дохода, полученного"
def vypiska_357_28 : String := " дохода, полученного от деятельности по кредитованию субъектов предпринимательства."
def vypiska_357_29 : String := "предпринимательства. Порядок определения налогооблагаемого дохода по банковской деятельности,"
def vypiska_357_30 : String := "овской деятельности, осуществляемой банками второго уровня, определяется совместно"
def vypiska_357_31 : String := "ределяется совместно уполномоченным органом и Национальным Банком. В целях применения"
def vypiska_357_32 : String := ". В целях применения настоящего подпункта к банковской деятельности, осуществляемой"
def vypiska_357_33 : String := "ости, осуществляемой банками второго уровня, также относится доход в виде вознаграждения"
def vypiska_357_34 : String := " виде вознаграждения и доход от прироста стоимости по государственным эмиссионным"
def vypiska_357_35 : String := "ственным эмиссионным ценным бумагам, выпущенным Национальным Банком; от деятельности"
def vypiska_357_36 : String := "ком; от деятельности казино, зала игровых автоматов, тотализатора и букмекерской"
def vypiska_357_37 : String := "атора и букмекерской конторы; 5) от иной деятельности, не предусмотренной подпунктами"
def vypiska_357_38 : String := "отренной подпунктами 1), 2), 3) и 4) настоящего пункта, – 20 процентов. 3. В целях"
def vypiska_357_39 : String := "роцентов. 3. В целях применения подпунктов 1) и 2) пункта 2 к доходам, полученным"
def vypiska_357_40 : String := " доходам, полученным от осуществления деятельности, указанной в данных подпунктах,"
def vypiska_357_41 : String := "в данных подпунктах, относятся в том числе бюджетные субсидии, предоставленные производителям"
def vypiska_357_42 : String := "енные производителям сельскохозяйственной продукции в соответствии с Законом Республики"
def vypiska_357_43 : String := "с Законом Республики Казахстан \"О государственном регулировании развития агропромышленного"
def vypiska_357_44 : String := "ия агропромышленного комплекса и сельских территорий\" и иным законодательством Республики"
def vypiska_357_45 : String := "тельством Республики Казахстан."
theorem neg_357_1 : contains vypiska_357_1 "индивидуальн" = false ∧ contains vypiska_357_1 "Индивидуальн" = false := by decide +kernel
theorem neg_357_2 : contains vypiska_357_2 "индивидуальн" = false ∧ contains vypiska_357_2 "Индивидуальн" = false := by decide +kernel
theorem neg_357_3 : contains vypiska_357_3 "индивидуальн" = false ∧ contains vypiska_357_3 "Индивидуальн" = false := by decide +kernel
theorem neg_357_4 : contains vypiska_357_4 "индивидуальн" = false ∧ contains vypiska_357_4 "Индивидуальн" = false := by decide +kernel
theorem neg_357_5 : contains vypiska_357_5 "индивидуальн" = false ∧ contains vypiska_357_5 "Индивидуальн" = false := by decide +kernel
theorem neg_357_6 : contains vypiska_357_6 "индивидуальн" = false ∧ contains vypiska_357_6 "Индивидуальн" = false := by decide +kernel
theorem neg_357_7 : contains vypiska_357_7 "индивидуальн" = false ∧ contains vypiska_357_7 "Индивидуальн" = false := by decide +kernel
theorem neg_357_8 : contains vypiska_357_8 "индивидуальн" = false ∧ contains vypiska_357_8 "Индивидуальн" = false := by decide +kernel
theorem neg_357_9 : contains vypiska_357_9 "индивидуальн" = false ∧ contains vypiska_357_9 "Индивидуальн" = false := by decide +kernel
theorem neg_357_10 : contains vypiska_357_10 "индивидуальн" = false ∧ contains vypiska_357_10 "Индивидуальн" = false := by decide +kernel
theorem neg_357_11 : contains vypiska_357_11 "индивидуальн" = false ∧ contains vypiska_357_11 "Индивидуальн" = false := by decide +kernel
theorem neg_357_12 : contains vypiska_357_12 "индивидуальн" = false ∧ contains vypiska_357_12 "Индивидуальн" = false := by decide +kernel
theorem neg_357_13 : contains vypiska_357_13 "индивидуальн" = false ∧ contains vypiska_357_13 "Индивидуальн" = false := by decide +kernel
theorem neg_357_14 : contains vypiska_357_14 "индивидуальн" = false ∧ contains vypiska_357_14 "Индивидуальн" = false := by decide +kernel
theorem neg_357_15 : contains vypiska_357_15 "индивидуальн" = false ∧ contains vypiska_357_15 "Индивидуальн" = false := by decide +kernel
theorem neg_357_16 : contains vypiska_357_16 "индивидуальн" = false ∧ contains vypiska_357_16 "Индивидуальн" = false := by decide +kernel
theorem neg_357_17 : contains vypiska_357_17 "индивидуальн" = false ∧ contains vypiska_357_17 "Индивидуальн" = false := by decide +kernel
theorem neg_357_18 : contains vypiska_357_18 "индивидуальн" = false ∧ contains vypiska_357_18 "Индивидуальн" = false := by decide +kernel
theorem neg_357_19 : contains vypiska_357_19 "индивидуальн" = false ∧ contains vypiska_357_19 "Индивидуальн" = false := by decide +kernel
theorem neg_357_20 : contains vypiska_357_20 "индивидуальн" = false ∧ contains vypiska_357_20 "Индивидуальн" = false := by decide +kernel
theorem neg_357_21 : contains vypiska_357_21 "индивидуальн" = false ∧ contains vypiska_357_21 "Индивидуальн" = false := by decide +kernel
theorem neg_357_22 : contains vypiska_357_22 "индивидуальн" = false ∧ contains vypiska_357_22 "Индивидуальн" = false := by decide +kernel
theorem neg_357_23 : contains vypiska_357_23 "индивидуальн" = false ∧ contains vypiska_357_23 "Индивидуальн" = false := by decide +kernel
theorem neg_357_24 : contains vypiska_357_24 "индивидуальн" = false ∧ contains vypiska_357_24 "Индивидуальн" = false := by decide +kernel
theorem neg_357_25 : contains vypiska_357_25 "индивидуальн" = false ∧ contains vypiska_357_25 "Индивидуальн" = false := by decide +kernel
theorem neg_357_26 : contains vypiska_357_26 "индивидуальн" = false ∧ contains vypiska_357_26 "Индивидуальн" = false := by decide +kernel
theorem neg_357_27 : contains vypiska_357_27 "индивидуальн" = false ∧ contains vypiska_357_27 "Индивидуальн" = false := by decide +kernel
theorem neg_357_28 : contains vypiska_357_28 "индивидуальн" = false ∧ contains vypiska_357_28 "Индивидуальн" = false := by decide +kernel
theorem neg_357_29 : contains vypiska_357_29 "индивидуальн" = false ∧ contains vypiska_357_29 "Индивидуальн" = false := by decide +kernel
theorem neg_357_30 : contains vypiska_357_30 "индивидуальн" = false ∧ contains vypiska_357_30 "Индивидуальн" = false := by decide +kernel
theorem neg_357_31 : contains vypiska_357_31 "индивидуальн" = false ∧ contains vypiska_357_31 "Индивидуальн" = false := by decide +kernel
theorem neg_357_32 : contains vypiska_357_32 "индивидуальн" = false ∧ contains vypiska_357_32 "Индивидуальн" = false := by decide +kernel
theorem neg_357_33 : contains vypiska_357_33 "индивидуальн" = false ∧ contains vypiska_357_33 "Индивидуальн" = false := by decide +kernel
theorem neg_357_34 : contains vypiska_357_34 "индивидуальн" = false ∧ contains vypiska_357_34 "Индивидуальн" = false := by decide +kernel
theorem neg_357_35 : contains vypiska_357_35 "индивидуальн" = false ∧ contains vypiska_357_35 "Индивидуальн" = false := by decide +kernel
theorem neg_357_36 : contains vypiska_357_36 "индивидуальн" = false ∧ contains vypiska_357_36 "Индивидуальн" = false := by decide +kernel
theorem neg_357_37 : contains vypiska_357_37 "индивидуальн" = false ∧ contains vypiska_357_37 "Индивидуальн" = false := by decide +kernel
theorem neg_357_38 : contains vypiska_357_38 "индивидуальн" = false ∧ contains vypiska_357_38 "Индивидуальн" = false := by decide +kernel
theorem neg_357_39 : contains vypiska_357_39 "индивидуальн" = false ∧ contains vypiska_357_39 "Индивидуальн" = false := by decide +kernel
theorem neg_357_40 : contains vypiska_357_40 "индивидуальн" = false ∧ contains vypiska_357_40 "Индивидуальн" = false := by decide +kernel
theorem neg_357_41 : contains vypiska_357_41 "индивидуальн" = false ∧ contains vypiska_357_41 "Индивидуальн" = false := by decide +kernel
theorem neg_357_42 : contains vypiska_357_42 "индивидуальн" = false ∧ contains vypiska_357_42 "Индивидуальн" = false := by decide +kernel
theorem neg_357_43 : contains vypiska_357_43 "индивидуальн" = false ∧ contains vypiska_357_43 "Индивидуальн" = false := by decide +kernel
theorem neg_357_44 : contains vypiska_357_44 "индивидуальн" = false ∧ contains vypiska_357_44 "Индивидуальн" = false := by decide +kernel
theorem neg_357_45 : contains vypiska_357_45 "индивидуальн" = false ∧ contains vypiska_357_45 "Индивидуальн" = false := by decide +kernel
