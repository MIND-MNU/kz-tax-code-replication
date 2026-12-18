/-! Сертификат находки Н2-15 (реестр docs/v2/nahodki.md).
Норма: НК ст. 615 п. 3 таблица, строка 4.2 (первичная регистрация легковых автомобилей категории M1 без электродвигателей): до 2 лет 0,25 МРП, от 2 до 3 лет 50 МРП, от 3 лет 500 МРП.
Официальный текст: sources/nk/st_0615.txt
Утверждение: Автомобиль M1: до 2 лет 0,25 МРП = 1 081 тг, от 2 до 3 лет 50 МРП = 216 250 тг (в 200 раз больше), от 3 лет 500 МРП = 2 162 500 тг (ещё в 10 раз). Один год возраста при ввозе меняет сбор в 200 раз.
Данные: МРП 4 325 тг (sources/budget2026_rus.txt ст. 7 пп. 4) (строка 35)); сбор в сотых долях тенге: 0,25 МРП = 108 125. -/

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

/-- Ст. 615 п. 3, строка 4.2 (дословно). -/
def vypiska_t42 : String := "4.2. транспортные средства категории М1, за исключением транспортных средств с электродвигателями: 4.2.1. до 2 лет, включая год выпуска 0,25 4.2.2. от 2 до 3 лет, включая год выпуска 50 4.2.3. от 3 лет и выше, включая год выпуска 500"

/-- До 2 лет: 0,25 МРП. -/
theorem l1 : contains vypiska_t42 "4.2.1. до 2 лет, включая год выпуска 0,25" = true := by decide +kernel

/-- От 2 до 3 лет: 50 МРП. -/
theorem l2 : contains vypiska_t42 "4.2.2. от 2 до 3 лет, включая год выпуска 50" = true := by decide +kernel

/-- От 3 лет: 500 МРП. -/
theorem l3 : contains vypiska_t42 "4.2.3. от 3 лет и выше, включая год выпуска 500" = true := by decide +kernel

def mrp : Nat := 4325
/-- Сбор в сотых долях тенге: ставка в сотых долях МРП (0,25 МРП = 25). -/
def sbor (stavka_sotye : Nat) : Nat := stavka_sotye * mrp
theorem s1 : sbor 25 = 108125 ∧ sbor 25 / 100 = 1081 := by decide
theorem s2 : sbor 5000 = 21625000 ∧ sbor 5000 / 100 = 216250 := by decide
theorem s3 : sbor 50000 = 216250000 ∧ sbor 50000 / 100 = 2162500 := by decide
/-- Переход от 2 к 3 годам: сбор растёт в 200 раз. -/
theorem raz200 : sbor 5000 = 200 * sbor 25 := by decide
/-- Следующий год: в 10 раз. -/
theorem raz10 : sbor 50000 = 10 * sbor 5000 := by decide
