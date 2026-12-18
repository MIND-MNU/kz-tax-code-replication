/-! Сертификат находки Н2-4-6 (реестр docs/v2/nahodki.md).
Норма: НК ст. 736 п. 3 пп. 3) и ст. 745 п. 4: срок по налогу на имущество «начинается с 1 числа месяца ... и (или) заканчивается не позднее восьми последовательных лет».
Официальный текст: sources/nk/st_0736.txt, sources/nk/st_0745.txt
Утверждение: Союз «и (или)» между началом и концом срока делает ограничение «не позднее восьми последовательных лет» необязательным: при чтении «и» срок ограничен и началом, и восемью годами, при чтении «или» достаточно одного условия. Пример: условие начала выполнено, восьмилетний предел нарушен: по «и» срок не применяется, по «или» применяется.
Данные: Предельный срок 8 последовательных лет (ст. 736 п. 3 пп. 3), ст. 745 п. 4); примеры: начало выполнено (истина), предел восьми лет нарушен (ложь). -/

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

/-- Ст. 736 п. 3 пп. 3), конец срока (дословно). -/
def vypiska_v736 : String := "и (или) заканчивается не позднее восьми последовательных лет"

/-- Ст. 745 п. 4, конец срока (дословно). -/
def vypiska_v745 : String := "и (или) заканчивается не позднее восьми последовательных лет"

/-- Ст. 736: союз «и (или)» перед «заканчивается». -/
theorem i_ili_736 : contains vypiska_v736 "и (или) заканчивается не позднее восьми" = true := by decide +kernel

/-- Ст. 745: тот же союз. -/
theorem i_ili_745 : contains vypiska_v745 "и (или) заканчивается не позднее восьми" = true := by decide +kernel

/-- Чтение «и»: нужны оба условия. -/
def chtenie_i (nachalo predel : Bool) : Bool := nachalo && predel
/-- Чтение «или»: достаточно одного условия. -/
def chtenie_ili (nachalo predel : Bool) : Bool := nachalo || predel
/-- Начало выполнено, восьмилетний предел нарушен: по «и» срок не применяется. -/
theorem po_i : chtenie_i true false = false := by decide
/-- Те же данные: по «или» срок применяется, то есть предел в восемь лет можно не соблюдать. -/
theorem po_ili : chtenie_ili true false = true := by decide
/-- Два чтения дают разный результат на одних данных. -/
theorem raznye : chtenie_i true false ≠ chtenie_ili true false := by decide

/-- Предельный срок в годах из выписки: «восьми последовательных лет» (число 8 берётся из этого текста). -/
def predel_let : Nat := 8
theorem predel_vosem : contains vypiska_v736 "восьми последовательных лет" = true ∧ predel_let = 8 := by constructor <;> decide +kernel
/-- Условие конца срока: срок в годах не больше восьми. -/
def konec (let_ : Nat) : Bool := decide (let_ ≤ predel_let)
/-- Предельный срок соблюдён по выписке: «и» требует и начала, и конца в пределах восьми лет; «или» достаточно одного. -/
def srokDejstvuet (chtenie_I : Bool) (nachalo : Bool) (let_ : Nat) : Bool :=
  if chtenie_I then chtenie_i nachalo (konec let_) else chtenie_ili nachalo (konec let_)
/-- Пример: срок начался с 1 числа месяца учёта первого актива (начало выполнено), длится 10 лет: по «и» условие не выполнено (предел 8 лет нарушен), по «или» выполнено. -/
theorem primer_10_let : srokDejstvuet true true 10 = false ∧ srokDejstvuet false true 10 = true := by decide
/-- Срок 8 лет с началом: оба чтения совпадают (разница видна только при нарушении предела). -/
theorem primer_8_let : srokDejstvuet true true 8 = true ∧ srokDejstvuet false true 8 = true := by decide
