/-! Сертификат находки Н-40 (реестр docs/nahodki.md).
Норма: НК ст. 725 п. 8 (доход ИП на упрощёнке от мены: положительная разница стоимости полученного и себестоимости переданного), п. 2 (при продаже доходом вся выручка), ст. 726 (4%).
Официальный текст: sources/nk/st_0725.txt, sources/nk/st_0726.txt
Утверждение: Товар себестоимостью 600 000, обмененный на товар стоимостью 1 000 000: доход 400 000, налог 16 000 тг; тот же товар, проданный за 1 000 000: доход 1 000 000, налог 40 000 тг; мена выгоднее на 24 000 тг.
Данные: себестоимость 600 000, стоимость 1 000 000 тг. -/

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

/-- Ст. 725 п. 8: доход от мены. -/
def vypiska_mena : String := "Доход от такой операции определяется как положительная разница между стоимостью полученных товаров, выполненных работ или оказанных услуг, подлежащей отражению в акте приема-передачи, и себестоимостью переданных товаров, выполненных работ или оказанных услуг"

/-- Ст. 726: ставка 4 процента. -/
def vypiska_st4 : String := "путем применения к объекту налогообложения за отчетный налоговый период ставки в размере 4 процентов"

/-- Доход от мены это разница с себестоимостью. -/
theorem raznica_s_sebest : contains vypiska_mena "положительная разница между стоимостью полученных товаров" = true := by decide +kernel

/-- Ставка 4 процента. -/
theorem st4_ok : contains vypiska_st4 "4 процентов" = true := by decide +kernel

def nalog (dohod : Nat) : Nat := dohod * 4 / 100
def dohod_mena (poluchennoe sebestoimost : Nat) : Nat := poluchennoe - sebestoimost
/-- Мена: доход 400 000, налог 16 000. -/
theorem mena_16000 : nalog (dohod_mena 1000000 600000) = 16000 := by decide
/-- Продажа за деньги: доход вся выручка 1 000 000, налог 40 000. -/
theorem prodazha_40000 : nalog 1000000 = 40000 := by decide
/-- Мена дешевле продажи на 24 000. -/
theorem raznica : nalog 1000000 - nalog (dohod_mena 1000000 600000) = 24000 := by decide
