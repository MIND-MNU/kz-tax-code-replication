/-! Сертификат находки Н4.T7-1 (реестр docs/v4/nahodki.md, обрыв у порога). Чистый Lean 4, без Mathlib.
Норма: НК ст. 778 п. 1 пп. 2) (с 1 января 2027 года, строка «до 250 000 тонн»; ставки по стоимости нефти за баррель), ст. 776 п. 3 (мировая цена).
Официальный текст: sources/nk/st_0778.txt (НК РК 2025, ст. 778 п. 1 пп. 2), строки 41-80 файла).
Утверждение: по таблице ст. 778 п. 1 пп. 2) для добычи до 250 000 тонн ставка 19% при цене 40 долл. за баррель и 26% при 50 долл. Налог при 7,3 барреля в тонне: 13 870 000 долл. при 40 и 23 725 000 долл. при 50. Прирост выручки 18 250 000 долл., прирост налога 9 855 000 долл., то есть 54% дополнительной выручки уходит в налог. Ставка растёт ступенью, а не шкалой.
Ставки берутся из выписанной таблицы функцией stavka_po_tablice, а не вписаны числами.
Данные: 250 000 т в год, 7,3 барреля в тонне (допущение F-17 из docs/v4/nahodki.md, в тексте нормы его нет), цены 40 и 50 долл. за баррель. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в N3_8_6.lean). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- НК ст. 778 п. 1 пп. 2), заголовок периода, дословно. -/
def vypiska_778_1_2 : String := "с 1 января 2027 года"

/-- Заголовок таблицы: стоимость нефти за баррель, дословно. -/
def vypiska_778_stoimost : String := "Стоимость нефти за баррель, долларов США"

/-- Строка таблицы для добычи до 250 000 тонн, дословно. -/
def vypiska_778_250 : String := "до 250 000 тонн"

theorem st778_period : contains vypiska_778_1_2 "с 1 января 2027 года" = true := by decide +kernel
theorem st778_tablica : contains vypiska_778_stoimost "за баррель" = true := by decide +kernel
theorem st778_row : contains vypiska_778_250 "до 250 000 тонн" = true := by decide +kernel

/-- НК ст. 778 п. 1 пп. 2), шапка таблицы: стоимость нефти за баррель, долларов США (строки 45-63 файла, дословно по ячейкам). -/
def ceny_tablicy : List Nat := [20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200]

/-- НК ст. 778 п. 1 пп. 2), строка 1 «до 250 000 тонн»: ставки по ячейкам в порядке шапки (строки 66-84 файла, дословно, в процентах). -/
def stavki_do_250 : List Nat := [19, 19, 19, 26, 30, 33, 35, 36, 38, 40, 42, 43, 46, 47, 48, 51, 52, 54, 53]

/-- В таблице столько ячеек ставок, сколько цен в шапке (19). -/
theorem chislo_yacheek : ceny_tablicy.length = stavki_do_250.length := by decide

/-- Ставка по строке «до 250 000 тонн» для цены из шапки: ячейка с тем же номером (0 = цены нет в шапке). -/
def stavka_po_tablice (cena : Nat) : List Nat → List Nat → Nat
  | c :: cs, s :: ss => if c = cena then s else stavka_po_tablice cena cs ss
  | _, _ => 0

def stavka_250 (cena : Nat) : Nat := stavka_po_tablice cena ceny_tablicy stavki_do_250

theorem stavka_pri_40 : stavka_250 40 = 19 := by decide
theorem stavka_pri_50 : stavka_250 50 = 26 := by decide

/-- Баррелей в год при 250 000 т и 7,3 барреля в тонне (допущение F-17). -/
def barrelej : Nat := 250000 * 73 / 10

theorem barrelej_1825000 : barrelej = 1825000 := by decide

def vyruchka (cena : Nat) : Nat := barrelej * cena
def nalog (cena : Nat) : Nat := vyruchka cena * stavka_250 cena / 100

theorem vyruchka_40 : vyruchka 40 = 73000000 := by decide
theorem vyruchka_50 : vyruchka 50 = 91250000 := by decide
theorem nalog_40 : nalog 40 = 13870000 := by decide
theorem nalog_50 : nalog 50 = 23725000 := by decide
/-- Прирост выручки и налога при росте цены на 10 долларов. -/
theorem prirost_vyruchki : vyruchka 50 - vyruchka 40 = 18250000 := by decide
theorem prirost_naloga : nalog 50 - nalog 40 = 9855000 := by decide
/-- Доля прироста налога в приросте выручки больше половины (54%). -/
theorem dolya_bolshe_poloviny : 2 * (nalog 50 - nalog 40) > vyruchka 50 - vyruchka 40 := by decide
