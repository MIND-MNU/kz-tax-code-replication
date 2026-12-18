/-! Сертификат находки Н3.5-6 (реестр docs/v3/nahodki.md).
Норма: НК ст. 557 п. 3 (СН ИП: 2 МРП за себя, 1 МРП за работника, «действующего на дату уплаты»), ст. 560 п. 1 (уплата не позднее 25 числа следующего месяца).
Официальный текст: sources/nk/st_0557.txt, sources/nk/st_0560.txt
Утверждение: ИП с 5 работниками: СН за декабрь 2026 при уплате до 31.12.2026 равен (2 + 5) x 4 325 = 30 275 тг, при уплате 25.01.2027 берётся МРП на новую дату: при росте МРП на 10 % (допущение, МРП 2027 в sources нет) 33 302 тг (реестр: 33 302,5), разница 3 027 тг за один налоговый период.
Данные: МРП 2026 = 4 325; рост МРП на 10 % в 2027 принят допущением реестра. -/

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

/-- Ст. 557 п. 3: СН ИП в МРП на дату уплаты. -/
def vypiska_p557 : String := "за себя – в 2-кратном размере месячного расчетного показателя, действующего на дату уплаты; за каждого работника в 1-кратном размере месячного расчетного показателя, действующего на дату уплаты."

/-- Ст. 560 п. 1: срок уплаты 25 число. -/
def vypiska_p560 : String := "1. Уплата социального налога производится не позднее 25 числа месяца, следующего за налоговым периодом, по месту нахождения налогоплательщика."

/-- За себя 2 МРП. -/
theorem sebya2 : contains vypiska_p557 "за себя – в 2-кратном размере" = true := by decide +kernel

/-- За работника 1 МРП. -/
theorem rabotnik1 : contains vypiska_p557 "за каждого работника в 1-кратном размере" = true := by decide +kernel

/-- МРП берётся на дату уплаты. -/
theorem data_uplaty : contains vypiska_p557 "действующего на дату уплаты" = true := by decide +kernel

/-- Срок 25 число следующего месяца. -/
theorem d25 : contains vypiska_p560 "не позднее 25 числа месяца, следующего за налоговым периодом" = true := by decide +kernel

def mrp26 : Nat := 4325
/-- МРП 2027 при росте 10 % в сотых долях тенге: 4 757,50. -/
def mrp27_x100 : Nat := mrp26 * 110
def sn_x100 (rabotnikov mrp_x100 : Nat) : Nat := (2 + rabotnikov) * mrp_x100
theorem sn_do_31_12 : sn_x100 5 (mrp26 * 100) = 3027500 := by decide
theorem sn_25_01 : sn_x100 5 mrp27_x100 = 3330250 := by decide
/-- Разница в сотых тенге: 302 750 (3 027,50 тг). -/
theorem raznica : sn_x100 5 mrp27_x100 - sn_x100 5 (mrp26 * 100) = 302750 := by decide
/-- Разница 10 % суммы за тот же период. -/
theorem desyat_procentov : (sn_x100 5 mrp27_x100 - sn_x100 5 (mrp26 * 100)) * 10 = sn_x100 5 (mrp26 * 100) := by decide
