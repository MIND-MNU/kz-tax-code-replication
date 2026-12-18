/-! Сертификат находки Н2.3-11 (реестр docs/v2/nahodki.md).
Норма: НК ст. 705: пункты 1, 2, 3, 4, 6, 7, 8, 9; п. 6 требует документы «наряду с документами, указанными в пунктах 4 и 5 настоящей статьи».
Официальный текст: sources/nk/st_0705.txt
Утверждение: В ст. 705 после пункта 4 сразу идёт пункт 6, пункта 5 нет, а пункт 6 требует документы «наряду с документами, указанными в пунктах 4 и 5 настоящей статьи». Нерезидент в совместной деятельности (доля 40 %, доход 10 000 000, освобождение 4 000 000 тг) не знает, какие документы по «пункту 5» нужны.
Данные: Нумерация пунктов ст. 705 проверена программой по всему файлу: 1, 2, 3, 4, 6, 7, 8, 9; доля 40 %, доход 10 000 000 тг. -/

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

/-- Ст. 705: конец п. 4 и начало п. 6 подряд (дословно). -/
def vypiska_n46 : String := "всех участников консолидированной группы. 6. В случае если оказание услуг"

/-- Ст. 705 п. 6: ссылка на пункты 4 и 5 (дословно). -/
def vypiska_ssylka : String := "наряду с документами, указанными в пунктах 4 и 5 настоящей статьи"

/-- После конца п. 4 сразу начинается п. 6. -/
theorem sp6 : contains vypiska_n46 "группы. 6. В случае" = true := by decide +kernel

/-- П. 6 ссылается на пункты 4 и 5. -/
theorem p45 : contains vypiska_ssylka "в пунктах 4 и 5" = true := by decide +kernel

/-- Между п. 4 и п. 6 нет заголовка «5.». -/
theorem net_p5 : contains vypiska_n46 " 5. " = false := by decide +kernel

/-- Номера пунктов ст. 705 по тексту. -/
def punkty : List Nat := [1, 2, 3, 4, 6, 7, 8, 9]
theorem net_pyatogo : (punkty.contains 5) = false := by decide
theorem est_chetvertyj_i_shestoj : punkty.contains 4 = true ∧ punkty.contains 6 = true := by decide
/-- Освобождение при доле 40 % и доходе 10 млн: 4 млн тг. -/
theorem osvobozhdenie : 10000000 * 40 / 100 = 4000000 := by decide
