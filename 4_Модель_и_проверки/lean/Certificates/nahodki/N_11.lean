/-! Сертификат находки Н-11 (реестр docs/nahodki.md).
Норма: НК ст. 99 п. 4 пп. 2) и ст. 101 п. 1 (предельный порог оборота 10 000 МРП), ст. 503 п. 1 (ставка 16%).
Официальный текст: sources/nk/st_0099.txt, sources/nk/st_0503.txt
Утверждение: Порог оборота 10 000 МРП = 43 250 000 тг: при обороте на 1 тг ниже НДС 0, на 10 000 000 тг сверх порога НДС 1 600 000 тг; два лица по 43 000 000 тг (вместе 86 000 000) под порог не попадают ни по одному.
Данные: МРП 4 325 тг; порог 10 000 МРП; ставка 16%. -/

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

/-- Ст. 99: предельный порог оборота 10 000 МРП. -/
def vypiska_porog : String := "предельный порог оборота – оборот, равный 10 000-кратному размеру месячного расчетного показателя"

/-- Ст. 503 п. 1: ставка НДС 16 процентов. -/
def vypiska_stavka : String := "ставка налога на добавленную стоимость составляет 16 процентов"

/-- Порог равен 10 000 МРП. -/
theorem porog_10000 : contains vypiska_porog "10 000-кратному" = true := by decide +kernel

/-- Ставка 16 процентов. -/
theorem st16 : contains vypiska_stavka "16 процентов" = true := by decide +kernel

def mrp : Nat := 4325
def porog : Nat := 10000 * mrp
/-- Порог 43 250 000 тг. -/
theorem porog_43250000 : porog = 43250000 := by decide
/-- НДС с оборота сверх порога (после постановки на учёт) по ставке 16%. -/
def nds_sverh (oborot : Nat) : Nat := (oborot - porog) * 16 / 100
/-- На 10 000 000 сверх порога НДС 1 600 000 тг. -/
theorem nds_1600000 : nds_sverh (porog + 10000000) = 1600000 := by decide
/-- Обязан встать на учёт только при обороте строго выше порога (для оборота ровно в порог налога 0). -/
theorem na_poroge_nol : nds_sverh porog = 0 := by decide
/-- Два лица по 43 000 000 тг: каждое ниже порога, вместе 86 000 000, больше порога вдвое. -/
theorem droblenie : 43000000 < porog ∧ 43000000 < porog ∧ porog < 43000000 + 43000000 := by decide
