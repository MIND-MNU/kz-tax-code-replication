/-! Сертификат находки Н3.7-16 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: НК ст. 335 п. 5 пп. 4) (уменьшение финансовой прибыли КИК на дивиденды, полученные одной КИК от другой), ст. 297, 339, 355 (статьи другого предмета).
Официальный текст: sources/nk/st_0335.txt строка 53; sources/nk/st_0297.txt строки 1, 2; sources/nk/st_0355.txt строки 1-4; sources/nk/st_0339.txt строки 1, 2, 4; sources/forms/formy_nalogovoy_otchetnosti_rus.txt (приказ с формами), строки 487, 1386, 1392, 2474, 2476; sources/nk/st_0346.txt строка 31.
Утверждение: формы КИК отсылают к «пункту 4 статьи 297», «подпункту 4) пункта 5 статьи 355», «пунктам 2 и 3 статьи 339», а ст. 297 (доход недропользователей) пунктов не имеет, ст. 355 (порядок перечисления КПН, удержанного у источника) состоит из пунктов 1 и 2, ст. 339 (убыток от предпринимательской деятельности) из пунктов 1 и 2 (п. 3 нет); уменьшение для КИК по подпункту 4) находится в ст. 335 п. 5 пп. 4). Пример: прибыль КИК 100 000 000, уменьшение 10 000 000: КПН 20 % с 90 000 000 = 18 000 000 вместо 20 000 000, разница 2 000 000 тг (462 МРП), если КИК не зарегистрирована в государстве с льготным налогообложением (ст. 335 п. 5 последняя часть), дивиденды ранее обложены в РК с финансовой прибыли другой КИК (п. 5 пп. 4) ч. 2), есть подтверждающие документы и прибыль не освобождена по ст. 334. Отсылка формы 150.10 (графа O) к «пункте 4 статьи 303» (ст. 303 из пунктов 1-3) по смыслу ведёт не в ст. 335, а в ст. 346 п. 4 (документы для зачёта налога на прибыль КИК): так ссылается графа N той же формы.
Перепроверка 10.12.2026 (docs/v5/pereprogon/3/Н3.7-16.csv): опровергается частично: для графы O 150.10 правка «заменить на ст. 335 (п. 11)» неверна, нужна ст. 346 п. 4.
Данные: прибыль КИК 100 000 000 тг, уменьшение 10 000 000 тг, ставка КПН 20 %, МРП 4 325 (числа реестра находки). -/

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

def vypiska_forma_297 : String := "В случае если налогоплательщик-резидент не применяет пункт 4 статьи 297 Налогового кодекса, то в данной графе указывается \"0\";"
def vypiska_forma_355 : String := "в графе I-1 указывается сумма уменьшения в соответствии с подпунктом 4) пункта 5 статьи 355 Налогового кодекса;"
def vypiska_forma_339 : String := "определяемая в соответствии с пунктами 2 и 3 статьи 339 Налогового кодекса, в иностранной валюте;"
def vypiska_297_zag : String := "Статья 297. Доход от корректировки расходов на геологическое изучение и подготовительные работы к добыче полезных ископаемых, а также других расходов недропользователей"
def vypiska_297_t : String := "Если размер сумм, корректирующих в соответствии со статьей 310 настоящего Кодекс"
def vypiska_355_zag : String := "Статья 355. Порядок перечисления корпоративного подоходного налога, удержанного у источника выплаты"
def vypiska_355_1 : String := "1. Налоговый агент обязан перечислить сумму корпоративного п"
def vypiska_355_2 : String := "2. Перечисление суммы корпоративного подоходного налога, уде"
def vypiska_355_3 : String := "Юридическое лицо – нерезидент, осуществляющее деятельность в"
def vypiska_339_zag : String := "Статья 339. Убыток от предпринимательской деятельности"
def vypiska_339_1 : String := "1. Убытком от предпринимательской деятел"
def vypiska_339_2 : String := "2. Не переносятся на последующие налогов"
def vypiska_335_4 : String := "4) сумма дивидендов, полученных одной контролируемой иностранной компанией от другой контролируемой иностранной компании, входящих в единую организационную структуру консолидированной группы."

/-- Формы КИК отсылают к п. 4 ст. 297, пп. 4) п. 5 ст. 355, пп. 2 и 3 ст. 339. -/
theorem formy_otsylki : contains vypiska_forma_297 "пункт 4 статьи 297" = true ∧ contains vypiska_forma_355 "подпунктом 4) пункта 5 статьи 355" = true ∧ contains vypiska_forma_339 "пунктами 2 и 3 статьи 339" = true := by decide +kernel
/-- Уменьшение на дивиденды от другой КИК стоит в ст. 335 п. 5 пп. 4). -/
theorem st335 : contains vypiska_335_4 "сумма дивидендов, полученных одной контролируемой иностранной компанией от другой" = true := by decide +kernel

def pribyl : Nat := 100000000
def umensh : Nat := 10000000
def kpn (b : Nat) : Nat := b * 20 / 100
/-- КПН 20 % со 100 000 000 без уменьшения 20 000 000, с уменьшением 18 000 000. -/
theorem kpn_chisla : kpn pribyl = 20000000 ∧ kpn (pribyl - umensh) = 18000000 := by decide
/-- Недозаявленное уменьшение стоит плательщику 2 000 000 тг, это 462 МРП (462 x 4 325 < 2 000 000 < 463 x 4 325). -/
theorem raznica : kpn pribyl - kpn (pribyl - umensh) = 2000000 ∧ 462 * 4325 < 2000000 ∧ 2000000 < 463 * 4325 := by decide

/-- Ст. 297 назван «Доход ... недропользователей»; текст начинается словом «Если» (пунктов не имеет). -/
theorem st297 : contains vypiska_297_zag "недропользователей" = true ∧ contains vypiska_297_t "Если размер сумм" = true := by decide +kernel
/-- Ст. 297 целиком: пункта 4 нет. -/
-- st297all: полный текст (556 знаков) разрезан на 9 кусков с перекрытием 20 знаков; куски дословные из источника.
def vypiska_st297all_1 : String := "Статья 297. Доход от корректировки расходов на геологическое"
def vypiska_st297all_2 : String := "дов на геологическое изучение и подготовительные работы к добыче полезных ископаемых,"
def vypiska_st297all_3 : String := "полезных ископаемых, а также других расходов недропользователей Если размер сумм,"
def vypiska_st297all_4 : String := "ей Если размер сумм, корректирующих в соответствии со статьей 310 настоящего Кодекса"
def vypiska_st297all_5 : String := "0 настоящего Кодекса стоимостный баланс группы по расходам до начала добычи, превышает"
def vypiska_st297all_6 : String := "ла добычи, превышает размер последнего на начало налогового периода с учетом произведенных"
def vypiska_st297all_7 : String := "учетом произведенных расходов в налоговом периоде, величина превышения подлежит включению"
def vypiska_st297all_8 : String := "я подлежит включению в совокупный годовой доход. Размер данной группы на конец налогового"
def vypiska_st297all_9 : String := " на конец налогового периода становится равным нулю."
theorem neg_st297all_1 : contains vypiska_st297all_1 " 4. " = false := by decide +kernel
theorem neg_st297all_2 : contains vypiska_st297all_2 " 4. " = false := by decide +kernel
theorem neg_st297all_3 : contains vypiska_st297all_3 " 4. " = false := by decide +kernel
theorem neg_st297all_4 : contains vypiska_st297all_4 " 4. " = false := by decide +kernel
theorem neg_st297all_5 : contains vypiska_st297all_5 " 4. " = false := by decide +kernel
theorem neg_st297all_6 : contains vypiska_st297all_6 " 4. " = false := by decide +kernel
theorem neg_st297all_7 : contains vypiska_st297all_7 " 4. " = false := by decide +kernel
theorem neg_st297all_8 : contains vypiska_st297all_8 " 4. " = false := by decide +kernel
theorem neg_st297all_9 : contains vypiska_st297all_9 " 4. " = false := by decide +kernel
/-- Ст. 355 назван «Порядок перечисления КПН, удержанного у источника»; пункты 1 и 2. -/
theorem st355 : contains vypiska_355_zag "удержанного у источника выплаты" = true ∧ contains vypiska_355_1 "1. Налоговый агент" = true ∧ contains vypiska_355_2 "2. Перечисление" = true := by decide +kernel
/-- Ст. 355 целиком: пункта 5 нет (проверка по строке «5. », не по «355. » в заголовке). -/
-- st355all: полный текст (807 знаков) разрезан на 13 кусков с перекрытием 20 знаков; куски дословные из источника.
def vypiska_st355all_1 : String := "Статья 355. Порядок перечисления корпоративного подоходного налога,"
def vypiska_st355all_2 : String := " подоходного налога, удержанного у источника выплаты 1. Налоговый агент обязан перечислить"
def vypiska_st355all_3 : String := "т обязан перечислить сумму корпоративного подоходного налога, удержанного у источника"
def vypiska_st355all_4 : String := "ржанного у источника выплаты, не позднее двадцати пяти календарных дней после окончания"
def vypiska_st355all_5 : String := "дней после окончания месяца, в котором была осуществлена выплата дохода, облагаемого"
def vypiska_st355all_6 : String := " дохода, облагаемого у источника выплаты, если иное не предусмотрено настоящим Кодексом."
def vypiska_st355all_7 : String := " настоящим Кодексом. 2. Перечисление суммы корпоративного подоходного налога, удержанного"
def vypiska_st355all_8 : String := " налога, удержанного у источника выплаты, осуществляется по месту нахождения налогового"
def vypiska_st355all_9 : String := "ахождения налогового агента. Юридическое лицо – нерезидент, осуществляющее деятельность"
def vypiska_st355all_10 : String := "вляющее деятельность в Республике Казахстан через постоянное учреждение, производит"
def vypiska_st355all_11 : String := "реждение, производит перечисление суммы корпоративного подоходного налога, удержанного"
def vypiska_st355all_12 : String := " налога, удержанного у источника выплаты, в бюджет по месту нахождения постоянного"
def vypiska_st355all_13 : String := "хождения постоянного учреждения."
theorem neg_st355all_1 : contains vypiska_st355all_1 " 5. " = false := by decide +kernel
theorem neg_st355all_2 : contains vypiska_st355all_2 " 5. " = false := by decide +kernel
theorem neg_st355all_3 : contains vypiska_st355all_3 " 5. " = false := by decide +kernel
theorem neg_st355all_4 : contains vypiska_st355all_4 " 5. " = false := by decide +kernel
theorem neg_st355all_5 : contains vypiska_st355all_5 " 5. " = false := by decide +kernel
theorem neg_st355all_6 : contains vypiska_st355all_6 " 5. " = false := by decide +kernel
theorem neg_st355all_7 : contains vypiska_st355all_7 " 5. " = false := by decide +kernel
theorem neg_st355all_8 : contains vypiska_st355all_8 " 5. " = false := by decide +kernel
theorem neg_st355all_9 : contains vypiska_st355all_9 " 5. " = false := by decide +kernel
theorem neg_st355all_10 : contains vypiska_st355all_10 " 5. " = false := by decide +kernel
theorem neg_st355all_11 : contains vypiska_st355all_11 " 5. " = false := by decide +kernel
theorem neg_st355all_12 : contains vypiska_st355all_12 " 5. " = false := by decide +kernel
theorem neg_st355all_13 : contains vypiska_st355all_13 " 5. " = false := by decide +kernel
/-- Ст. 339 назван «Убыток от предпринимательской деятельности»; пункты 1 и 2. -/
theorem st339 : contains vypiska_339_zag "Убыток от предпринимательской деятельности" = true ∧ contains vypiska_339_1 "1. Убытком" = true ∧ contains vypiska_339_2 "2. Не переносятся" = true := by decide +kernel
/-- Ст. 339 целиком: пункта 3 нет, текст кончается пунктом 2. -/
-- st339all: полный текст (1247 знаков) разрезан на 20 кусков с перекрытием 20 знаков; куски дословные из источника.
def vypiska_st339all_1 : String := "Статья 339. Убыток от предпринимательской деятельности 1. Убытком"
def vypiska_st339all_2 : String := "тельности 1. Убытком от предпринимательской деятельности признается отрицательное"
def vypiska_st339all_3 : String := "нается отрицательное значение, полученное при применении формулы в соответствии с"
def vypiska_st339all_4 : String := "улы в соответствии с пунктом 1 статьи 236 настоящего Кодекса. Если иное не установлено"
def vypiska_st339all_5 : String := " иное не установлено настоящей статьей, убыток от предпринимательской деятельности"
def vypiska_st339all_6 : String := "ельской деятельности за налоговый период переносится последовательно на последующие"
def vypiska_st339all_7 : String := "ельно на последующие десять налоговых периодов включительно и компенсируется за счет"
def vypiska_st339all_8 : String := "мпенсируется за счет налогооблагаемого дохода за эти налоговые периоды. Облагаемый"
def vypiska_st339all_9 : String := " периоды. Облагаемый доход контролируемых иностранных компаний и постоянных учреждений"
def vypiska_st339all_10 : String := "остоянных учреждений контролируемых иностранных компаний, за исключением зарегистрированных"
def vypiska_st339all_11 : String := "м зарегистрированных в государствах с льготным налогообложением, уменьшается на сумму"
def vypiska_st339all_12 : String := "уменьшается на сумму убытков от предпринимательской деятельности в Республике Казахстан,"
def vypiska_st339all_13 : String := "еспублике Казахстан, возникших за отчетный и два предыдущих налоговых периода, последовательно"
def vypiska_st339all_14 : String := "ода, последовательно предшествующих отчетному налоговому периоду. Убытки, учтенные"
def vypiska_st339all_15 : String := "ду. Убытки, учтенные в текущем и (или) предыдущих периодах за счет объектов налогообложения,"
def vypiska_st339all_16 : String := "тов налогообложения, определенных статьей 235 настоящего Кодекса, не учитываются."
def vypiska_st339all_17 : String := "кса, не учитываются. 2. Не переносятся на последующие налоговые периоды убытки от"
def vypiska_st339all_18 : String := "ые периоды убытки от предпринимательской деятельности, полученные дочерней организацией"
def vypiska_st339all_19 : String := "очерней организацией банка, приобретающей сомнительные и безнадежные активы родительского"
def vypiska_st339all_20 : String := "активы родительского банка."
theorem neg_st339all_1 : contains vypiska_st339all_1 " 3. " = false := by decide +kernel
theorem neg_st339all_2 : contains vypiska_st339all_2 " 3. " = false := by decide +kernel
theorem neg_st339all_3 : contains vypiska_st339all_3 " 3. " = false := by decide +kernel
theorem neg_st339all_4 : contains vypiska_st339all_4 " 3. " = false := by decide +kernel
theorem neg_st339all_5 : contains vypiska_st339all_5 " 3. " = false := by decide +kernel
theorem neg_st339all_6 : contains vypiska_st339all_6 " 3. " = false := by decide +kernel
theorem neg_st339all_7 : contains vypiska_st339all_7 " 3. " = false := by decide +kernel
theorem neg_st339all_8 : contains vypiska_st339all_8 " 3. " = false := by decide +kernel
theorem neg_st339all_9 : contains vypiska_st339all_9 " 3. " = false := by decide +kernel
theorem neg_st339all_10 : contains vypiska_st339all_10 " 3. " = false := by decide +kernel
theorem neg_st339all_11 : contains vypiska_st339all_11 " 3. " = false := by decide +kernel
theorem neg_st339all_12 : contains vypiska_st339all_12 " 3. " = false := by decide +kernel
theorem neg_st339all_13 : contains vypiska_st339all_13 " 3. " = false := by decide +kernel
theorem neg_st339all_14 : contains vypiska_st339all_14 " 3. " = false := by decide +kernel
theorem neg_st339all_15 : contains vypiska_st339all_15 " 3. " = false := by decide +kernel
theorem neg_st339all_16 : contains vypiska_st339all_16 " 3. " = false := by decide +kernel
theorem neg_st339all_17 : contains vypiska_st339all_17 " 3. " = false := by decide +kernel
theorem neg_st339all_18 : contains vypiska_st339all_18 " 3. " = false := by decide +kernel
theorem neg_st339all_19 : contains vypiska_st339all_19 " 3. " = false := by decide +kernel
theorem neg_st339all_20 : contains vypiska_st339all_20 " 3. " = false := by decide +kernel

/-- Форма 150.10 графа O (дословно, скопировано из sources/forms/formy_nalogovoy_otchetnosti_rus.txt:2476). -/
def vypiska_forma_150_O : String := "при условии наличия у налогоплательщика-резидента подтверждающих документов, указанных в пункте 4 статьи 303 Налогового кодекса"
/-- Форма 150.10 графа N (дословно, скопировано из sources/forms/formy_nalogovoy_otchetnosti_rus.txt:2474). -/
def vypiska_forma_150_N : String := "подтверждающих документов, указанных в пункте 4 статьи 346 Налогового кодекса"
/-- НК ст. 346 п. 4: документы для зачёта (дословно, скопировано из sources/nk/st_0346.txt:31). -/
def vypiska_346_4 : String := "Для применения настоящего пункта у резидента должны быть в наличии (с обязательным переводом на казахский или русский язык) следующие документы:"
/-- Графа O ссылается на п. 4 ст. 303, соседняя графа N того же налога на прибыль на п. 4 ст. 346, где перечислены документы. -/
theorem forma_150_303_346 : contains vypiska_forma_150_O "пункте 4 статьи 303" = true ∧ contains vypiska_forma_150_N "пункте 4 статьи 346" = true ∧ contains vypiska_346_4 "следующие документы" = true := by decide +kernel
