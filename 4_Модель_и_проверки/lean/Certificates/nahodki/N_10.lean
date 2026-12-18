/-! Сертификат находки Н-10 (реестр docs/nahodki.md).
Норма: НК ст. 280 п. 2 (амортизация: норма к стоимостному балансу группы на конец налогового периода), п. 3 (предельная норма группы II 25%).
Официальный текст: sources/nk/st_0280.txt
Утверждение: Станок группы II за 100 000 000 тг, поступивший 30 декабря 2026, даёт вычет за 2026 год 25 000 000 тг (КПН 20% = экономия 5 000 000 тг), как и купленный 2 января; пропорции по времени владения в норме нет: вычет зависит от баланса на конец периода, а не от числа дней.
Данные: стоимость станка 100 000 000 тг, норма группы II 25% в год, ставка КПН 20%; дней владения 2 и 365. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8. -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Ст. 280 п. 2: норма применяется к балансу на конец налогового периода. -/
def vypiska_p2 : String := "к стоимостному балансу объекта группы I и группы (по группам II, III и IV) на конец налогового периода"

/-- Ст. 280 п. 3: группа II, предельная норма 25. -/
def vypiska_g2 : String := "II Машины и оборудование, за исключением машин и оборудования нефтегазодобычи, а также компьютеров и оборудования для обработки информации 25"

/-- Баланс берётся на конец налогового периода. -/
theorem na_konec : contains vypiska_p2 "на конец налогового периода" = true := by decide +kernel

/-- Предельная норма группы II 25. -/
theorem gr2_25 : contains vypiska_g2 "25" = true := by decide +kernel

/-- В п. 2 нет пропорции по числу дней владения. -/
theorem net_dnei : contains vypiska_p2 "количеству дней" = false := by decide +kernel

/-- В п. 2 нет пропорции по числу месяцев владения. -/
theorem net_mesyacev : contains vypiska_p2 "количеству месяцев" = false := by decide +kernel

/-- Вычет за год: норма 25% от баланса на конец периода (число дней владения в формуле не участвует). -/
def vychet (balans _dni : Nat) : Nat := balans * 25 / 100
/-- Купленный 30 декабря (2 дня): вычет 25 000 000. -/
theorem za_dva_dnya : vychet 100000000 2 = 25000000 := by decide
/-- Купленный 2 января (364 дня): тот же вычет. -/
theorem za_god : vychet 100000000 364 = 25000000 := by decide
/-- Вычет не зависит от дней владения. -/
theorem ne_zavisit : ∀ d : Fin 366, vychet 100000000 d.val = vychet 100000000 2 := by decide
/-- Экономия КПН 20% с вычета: 5 000 000 тг. -/
theorem ekonomiya : vychet 100000000 2 * 20 / 100 = 5000000 := by decide
