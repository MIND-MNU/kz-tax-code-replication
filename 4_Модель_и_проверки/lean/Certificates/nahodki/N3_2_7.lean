/-! Сертификат находки Н3.2-7 (реестр docs/v3/nahodki.md).
Норма: НК ст. 723 п. 1 пп. 1) (предельный доход упрощёнки 600 000 МРП).
Официальный текст: sources/nk/st_0723.txt
Утверждение: Предел упрощёнки 600 000 x 4 325 = 2 595 000 000 тг. Субъект 1065 (ИП, 229 работников): при обороте 2 595 000 000 нагрузка 172 459 173 тг (6,6 %), при 2 595 000 001 тг на общем порядке 339 378 731 тг (13,1 %): прибавка 166 919 558 тг за один тенге оборота (экспорт 388 706 033 тг по нулевой ставке, НК ст. 503 п. 4 ч. 1). Если экспорт не подтверждён (ст. 503 п. 4 ч. 2): 401 571 696 тг (15,5 %), прибавка 229 112 523 тг (прежнее число записи).
Данные: МРП 4 325 тг; нагрузки 172 459 173, 339 378 731 и 401 571 696 тг (vat_export='unconfirmed') пересчитаны ядром nk после правки W1-A (docs/v5/yadro/w1a_nds_eksport.md, 10.12.2026) (nagruzka.subject_row, predelnye.bump_subject, субъект 1065) и сверены с data/results/v3_nagruzka.csv. -/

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

/-- Ст. 723 п. 1 пп. 1): предел 600 000 МРП. -/
def vypiska_p723 : String := "1) предельный доход которых за календарный год не превышает 600 000-кратный размер месячного расчетного показателя, действ"

/-- Предел 600 000 МРП. -/
theorem m600 : contains vypiska_p723 "600 000-кратный размер месячного расчетного показателя" = true := by decide +kernel

def mrp : Nat := 4325
def predel : Nat := 600000 * mrp
theorem predel_znach : predel = 2595000000 := by decide
/-- Нагрузка до предела (упрощёнка) и после (общий порядок) по расчёту ядра nk, экспорт по нулевой ставке. -/
def do_predela : Nat := 172459173
def posle_predela : Nat := 339378731
theorem pribavka : posle_predela - do_predela = 166919558 := by decide
/-- Прибавка за один тенге оборота больше 166 000 000 тг. -/
theorem pribavka_166 : 166000000 < posle_predela - do_predela := by decide
/-- Доля нагрузки в обороте: 6,6 % до и 13,1 % после (округление до десятой). -/
theorem dolya_do : (do_predela * 1000 + predel / 2) / predel = 66 := by decide
theorem dolya_posle : (posle_predela * 1000 + predel / 2) / predel = 131 := by decide
/-- Нагрузка выросла почти вдвое: в 1,9 раза и более, меньше чем в 2 раза. -/
theorem v_raza : 19 * do_predela < 10 * posle_predela ∧ posle_predela < 2 * do_predela := by decide
/-- Экспорт не подтверждён (НК ст. 503 п. 4 ч. 2): весь оборот по 16 %, прибавка 229 112 523 тг. -/
def posle_predela_nepodtv : Nat := 401571696
theorem pribavka_nepodtv : posle_predela_nepodtv - do_predela = 229112523 := by decide
/-- Разница вариантов: 16 % от экспорта после прибавки (388 706 033 тг), 62 192 965 тг. -/
theorem raznica_eksport : posle_predela_nepodtv - posle_predela = 62192965 := by decide
