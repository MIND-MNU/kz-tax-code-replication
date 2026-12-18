/-! Сертификат находки Н2-2-2 (реестр см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 632 п. 2 (рассрочка платы за промысловое рыболовство при сумме более 350 МРП: 20% до 25 декабря, 40% и 40% позже).
Официальный текст: sources/nk/st_0632.txt (Налоговый кодекс РК, редакция 2026, adilet.zan.kz), строки 5, 6, 7.
Утверждение: плата ровно 350 МРП (1 513 750 тг) вносится вся до получения разрешения, плата 350,01 МРП (больше на 43 тг) даёт отсрочку 80 процентов, около 1 211 034 тг.
Данные: МРП 2026 4 325 тг (sources/budget2026_rus.txt), плата в сотых долях МРП; доли «от общей квоты» читаются как доли суммы платы (развилка Р2-2-3). -/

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

/-- Порог рассрочки (дословно из официального файла). -/
def vypiska_porog : String := "Уплата платы за пользование видами животных, являющихся объектами промыслового рыболовства, при превышении суммы платы, подлежащей уплате в бюджет, в сумме более 350-кратного размера"

/-- Доля до 25 декабря (дословно из официального файла). -/
def vypiska_dek : String := "до 25 декабря текущего года – 20 процентов от общей квоты, выданной в текущем году;"

/-- Доля до 25 марта (дословно из официального файла). -/
def vypiska_mart : String := "до 25 марта года, следующего за годом, в котором выдана квота, – 40 процентов от общей квоты, выданной в текущем году;"

/-- Рассрочка платит только при сумме «более 350-кратного размера» МРП. -/
theorem porog : contains vypiska_porog "более 350-кратного размера" = true := by decide +kernel
theorem dekabr : contains vypiska_dek "20 процентов" = true := by decide +kernel
theorem mart : contains vypiska_mart "40 процентов" = true := by decide +kernel
def mrp : Nat := 4325
/-- Плата в сотых долях МРП. До порога вся сумма до получения разрешения, свыше 350 МРП 80 процентов в рассрочку. -/
def srazu (plata : Nat) : Nat := if plata > 350 * 100 then plata * mrp * 20 / 100 / 100 else plata * mrp / 100
def otsrochka (plata : Nat) : Nat := if plata > 350 * 100 then plata * mrp * 80 / 100 / 100 else 0
/-- Плата ровно 350 МРП: 1 513 750 тг сразу. -/
theorem rovno : srazu 35000 = 1513750 ∧ otsrochka 35000 = 0 := by decide
/-- Плата 350,01 МРП: 20 процентов сразу, 80 процентов (1 211 034 тг) отсрочены. -/
theorem chut_bolshe : otsrochka 35001 = 1211034 := by decide
/-- Разница платы 0,01 МРП (43 тг) даёт отсрочку 1,21 млн тг. -/
theorem raznitsa : 35001 * mrp / 100 - 35000 * mrp / 100 = 43 := by decide
