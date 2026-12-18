/-! Сертификат находки Н2-4-10 (реестр docs/v2/nahodki.md).
Норма: НК ст. 757 п. 12 части последняя: значение удельного веса определяется «в процентах до одной сотой доли (0,01%)».
Официальный текст: sources/nk/st_0757.txt
Утверждение: Общие расходы 1 000 000 тг поровну между тремя контрактами: доля 33,33 % x 3 = 99,99 %, распределено 999 900, остаток 100 тг не отнесён ни к одному контракту (правило об остатке в выписке отсутствует); при расходах 10 млрд потеря 1 000 000 тг.
Данные: Три контракта поровну; расходы 1 000 000 и 10 000 000 000 тг; доля в десятитысячных (3333 = 33,33 %). -/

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

/-- Ст. 757 п. 12, точность удельного веса (дословно). -/
def vypiska_p12 : String := "определяется недропользователем в процентах до одной сотой доли (0,01%)."

/-- Удельный вес с точностью до 0,01 %. -/
theorem sotaya : contains vypiska_p12 "до одной сотой доли (0,01%)" = true := by decide +kernel

/-- В выписке нет слов об остатке нераспределённой суммы. -/
theorem net_ostatka : contains vypiska_p12 "остат" = false := by decide +kernel

/-- Доля одного из трёх контрактов с точностью 0,01 % (в десятитысячных): 1/3 -> 3333. -/
def dolya : Nat := 10000 / 3
def raspredeleno (summa : Nat) : Nat := 3 * (summa * dolya / 10000)
theorem d : dolya = 3333 := by decide
/-- Сумма долей 99,99 %. -/
theorem summa_dolei : 3 * dolya = 9999 := by decide
/-- Из 1 000 000 распределено 999 900. -/
theorem r1 : raspredeleno 1000000 = 999900 := by decide
/-- Остаток 100 тг. -/
theorem o1 : 1000000 - raspredeleno 1000000 = 100 := by decide
/-- Из 10 млрд не распределён 1 млн тг. -/
theorem o10 : 10000000000 - raspredeleno 10000000000 = 1000000 := by decide
