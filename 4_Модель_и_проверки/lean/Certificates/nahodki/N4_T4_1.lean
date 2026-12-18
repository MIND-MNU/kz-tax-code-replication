/-! Сертификат находки Н4.T4-1 (реестр docs/v4/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: не НК. Methodology Handbook B-READY, второе издание, глава 8 «Налогообложение», раздел 6.2 и таблица 36 (инструмент сравнения Всемирного банка).
Официальный текст: vendor/v4/НЕ_ДЛЯ_ОПУБЛИКОВАНИЯ_bready_handbook_ed2_gl8_taxation.txt, строки 917-918, 955-958, 972 (текст главы 8 Handbook, извлечён pdftotext; не sources/, акта РК здесь нет, см. тест tests/test_applied_intl_ceq.py и test_applied_intl_bready.py).
Утверждение: текст называет столп II «31 балл (14 FFP, 16 SBP)», таблица 36 даёт 29 баллов (14 FFP, 15 SBP): расхождение 2 балла (сами слагаемые текста 14 + 16 = 30). Показатели 2.1.1 и 2.1.2 имеют по 2 балла, но пересчитанные значения 6,50 и 5,50 разные, а в категории 2.2 при тех же 2 баллах у каждого показателя по 6,25 (25 / 4); сумма категории 2.1 при этом 25,00. Оговорка: пересчёт «2 / 29 = 6,90» из реестра в Lean не проверяется, это оценка, а не строка источника.
Данные: значения в сотых: 650, 550, 650, 650; 625 x 4; 2500. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в N3_8_6). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Текст раздела 6.2 (дословно, строки 917-918 файла, перенос строки заменён пробелом). -/
def vypiska_text : String := "Pillar II covers 15 indicators with a total score of 31 points (14 points on firm flexibility and 16 points on"
/-- Таблица 36, показатель 2.1.1 с баллом (дословно, строка 955, пробелы выравнивания сжаты). -/
def vypiska_211 : String := "2.1.1 Online Service Taxpayer Portal 1 1 1 2 6.50"
/-- Таблица 36, показатель 2.1.2 с баллом (дословно, строка 956, пробелы сжаты). -/
def vypiska_212c : String := "2.1.2 Electronic Filing of Taxes 1 1 1 2 5.50"
/-- Таблица 36, показатель 2.1.3 с баллом (дословно, строка 957, пробелы сжаты). -/
def vypiska_213 : String := "2.1.3 Pre-Filled Tax Declarations 1 1 1 2 6.50"
/-- Таблица 36, показатель 2.1.4 с баллом (дословно, строка 958, пробелы сжаты). -/
def vypiska_214 : String := "2.1.4 Electronic Payment of Taxes 1 1 1 2 6.50"
/-- Таблица 36, итоговая строка (дословно, строка 972, пробелы сжаты). -/
def vypiska_itog : String := "Total 15 14 15 29 100.00"
/-- Таблица 36, показатель 2.1.2 (дословно, строка 956 без пробелов-выравнивания: название). -/
def vypiska_212 : String := "Electronic Filing of Taxes"
/-- Таблица 36, категория 2.2 (дословно, строка 959). -/
def vypiska_22 : String := "Data Management and System Integration"

/-- В тексте столп II назван 31 баллом. -/
theorem text_31 : contains vypiska_text "31 points" = true := by decide +kernel
/-- В таблице 36 есть показатель 2.1.2. -/
theorem tabl_212 : contains vypiska_212 "Electronic Filing" = true := by decide +kernel
/-- В таблице 36 есть категория 2.2. -/
theorem tabl_22 : contains vypiska_22 "Data Management" = true := by decide +kernel

/-- Текст называет 14 баллов FFP и 16 баллов SBP. -/
theorem text_14_16 : contains vypiska_text "(14 points on firm flexibility and 16 points on" = true := by decide +kernel
/-- Итоговая строка таблицы 36 содержит 14, 15 и итог 29. -/
theorem tabl_itog : contains vypiska_itog "15 14 15 29 100.00" = true := by decide +kernel
/-- Строки 2.1.1 и 2.1.2 таблицы 36 несут по 2 балла и значения 6.50 и 5.50. -/
theorem tabl_211_212 : contains vypiska_211 "2 6.50" = true ∧ contains vypiska_212c "2 5.50" = true := by decide +kernel

/-- Строки 2.1.3 и 2.1.4 таблицы 36 несут по 2 балла и значения 6.50 и 6.50 (kat21 = 650, 550, 650, 650 собрано из строк 955-958). -/
theorem tabl_213_214 : contains vypiska_213 "2 6.50" = true ∧ contains vypiska_214 "2 6.50" = true := by decide +kernel

/-- Баллы столпа II по таблице 36: FFP 14, SBP 15 (из итоговой строки выше). -/
def ffp : Nat := 14
def sbp : Nat := 15
/-- Баллы столпа II по тексту раздела 6.2. -/
def tekst_ffp : Nat := 14
def tekst_sbp : Nat := 16

/-- Итог столпа II в тексте раздела 6.2. -/
def tekst_itog : Nat := 31
/-- Таблица даёт 29 баллов, текст называет итог 31: расхождение 2 балла. -/
theorem raznica_ballov : tekst_itog - (ffp + sbp) = 2 ∧ ffp + sbp = 29 := by decide
/-- Текст расходится и сам с собой: слагаемые 14 + 16 дают 30, а не 31 (оговорка: это разбор строки 917-918, находка называет только 31 против 29). -/
theorem tekst_sam_s_soboj : tekst_ffp + tekst_sbp = 30 ∧ tekst_itog = 31 := by decide

/-- Пересчитанные значения 2.1.1 ... 2.1.4 в сотых. -/
def kat21 : List Nat := [650, 550, 650, 650]
/-- Сумма категории 2.1 равна 25,00. -/
theorem summa_21 : kat21.foldl (· + ·) 0 = 2500 := by decide
/-- Показатели 2.1.1 и 2.1.2 при равных 2 баллах получают разные значения. -/
theorem raznye_pri_ravnyh_ballah : (650 : Nat) ≠ 550 := by decide
/-- Равный вес дал бы 625 (2500 / 4), как у показателей категории 2.2. -/
theorem ravnyj_ves : 2500 / 4 = 625 := by decide
/-- Отклонение 2.1.2 от равного веса 75 сотых, 2.1.1 на 25 сотых. -/
theorem otkloneniya : 625 - 550 = 75 ∧ 650 - 625 = 25 := by decide
