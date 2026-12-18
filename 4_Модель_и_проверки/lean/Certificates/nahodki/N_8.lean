/-! Сертификат находки Н-8 (реестр docs/nahodki.md).
Норма: Соцкодекс ст. 245 п. 1 (объект СО не более 7 МЗП), ст. 251 п. 2 (ОПВР не менее 1 и не более 50 МЗП); НК ст. 556 п. 3 (СН от 14 МРП); закон об ОСМС ст. 27 п. 2-2 (потолок 40 МЗП).
Официальный текст: sources/social/st_0245.txt, sources/social/st_0251.txt, sources/nk/st_0556.txt, sources/osms/st_0027.txt
Утверждение: Нагрузка работодателя (ОПВР, СО, ООСМС, СН) на доход падает с ростом дохода: при 30 000 тг в месяц платежи 11 758 тг (39,2%), при 300 000 тг 48 840 тг (16,3%), при 5 000 000 тг 552 960 тг (11,1%); для дохода ниже МЗП нагрузка растёт из-за нижних минимумов.
Данные: МЗП 85 000, МРП 4 325 тг; ставки по реестру находки: ОПВ 10% (потолок 50 МЗП), ВОСМС 2% (20 МЗП), ОПВР 3,5%, СО 5%, ООСМС 3%, СН 6%. -/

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

/-- Соцкодекс ст. 245 п. 1: потолок объекта СО 7 МЗП. -/
def vypiska_so7 : String := "ежемесячный объект исчисления социальных отчислений от одного плательщика не должен превышать 7-кратный минимальный размер заработной платы"

/-- Соцкодекс ст. 251 п. 2: ОПВР не менее 1 и не более 50 МЗП. -/
def vypiska_opvr : String := "должен быть не менее минимального размера заработной платы и не должен превышать 50-кратный минимальный размер заработной платы"

/-- НК ст. 556 п. 3: нижний объект СН 14 МРП. -/
def vypiska_sn14 : String := "от одного теңге до 14-кратного месячного расчетного показателя"

/-- Закон об ОСМС ст. 27 п. 2-2: потолок 40 МЗП. -/
def vypiska_osms40 : String := "не должен превышать 40-кратный минимальный размер заработной платы"

/-- Потолок объекта СО 7 МЗП. -/
theorem so_7 : contains vypiska_so7 "7-кратный" = true := by decide +kernel

/-- ОПВР: нижняя граница 1 МЗП. -/
theorem opvr_1_50 : contains vypiska_opvr "не менее минимального размера заработной платы" = true := by decide +kernel

/-- ОПВР: верхняя граница 50 МЗП. -/
theorem opvr_50 : contains vypiska_opvr "50-кратный минимальный размер" = true := by decide +kernel

/-- СН: нижний объект 14 МРП. -/
theorem sn_14 : contains vypiska_sn14 "14-кратного" = true := by decide +kernel

/-- ООСМС: потолок 40 МЗП. -/
theorem osms_40 : contains vypiska_osms40 "40-кратный" = true := by decide +kernel

def mzp : Nat := 85000
def mrp : Nat := 4325
def clamp (x lo hi : Nat) : Nat := Nat.max lo (Nat.min x hi)
def opv (w : Nat) : Nat := Nat.min w (50 * mzp) / 10
def vosms (w : Nat) : Nat := Nat.min w (20 * mzp) * 2 / 100
def opvr (w : Nat) : Nat := clamp w mzp (50 * mzp) * 35 / 1000
def so (w : Nat) : Nat := clamp (w - opv w) mzp (7 * mzp) * 5 / 100
def oosms (w : Nat) : Nat := Nat.min w (40 * mzp) * 3 / 100
def sn (w : Nat) : Nat := Nat.max (w - opv w - vosms w) (14 * mrp) * 6 / 100
/-- Платежи работодателя (ОПВР, СО, ООСМС, СН) по реестру находки. -/
def itogo (w : Nat) : Nat := opvr w + so w + oosms w + sn w
/-- 30 000 тг: 2 975 + 4 250 + 900 + 3 633 = 11 758. -/
theorem w30000 : opvr 30000 = 2975 ∧ so 30000 = 4250 ∧ oosms 30000 = 900 ∧ sn 30000 = 3633 ∧ itogo 30000 = 11758 := by decide
/-- 300 000 тг: 10 500 + 13 500 + 9 000 + 15 840 = 48 840. -/
theorem w300000 : opvr 300000 = 10500 ∧ so 300000 = 13500 ∧ oosms 300000 = 9000 ∧ sn 300000 = 15840 ∧ itogo 300000 = 48840 := by decide
/-- 5 000 000 тг: 148 750 + 29 750 + 102 000 + 272 460 = 552 960. -/
theorem w5000000 : opvr 5000000 = 148750 ∧ so 5000000 = 29750 ∧ oosms 5000000 = 102000 ∧ sn 5000000 = 272460 ∧ itogo 5000000 = 552960 := by decide
/-- Нагрузка (платежи / доход) падает: 11 758/30 000 > 48 840/300 000 > 552 960/5 000 000 (сравнение перекрёстным умножением). -/
theorem regressiya : itogo 30000 * 300000 > itogo 300000 * 30000 ∧ itogo 300000 * 5000000 > itogo 5000000 * 300000 := by decide
/-- При доходе 30 000 нагрузка выше 39% (11 758 * 100 > 39 * 30 000), при 5 000 000 ниже 12%. -/
theorem granitsy : itogo 30000 * 100 > 39 * 30000 ∧ itogo 5000000 * 100 < 12 * 5000000 := by decide
