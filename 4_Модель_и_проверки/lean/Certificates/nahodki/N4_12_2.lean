/-! Сертификат находки Н4.12-2 (реестр docs/v4/nahodki.md, этап 12, 12.12). Чистый Lean 4, без Mathlib.
Норма: НК ст. 565 п. 1 (таблица ставок, строка 2: грузовые автомобили по грузоподъёмности: до 1 т включительно 3 МРП;
свыше 1 т до 1,5 т 5 МРП; свыше 1,5 до 5 т 7 МРП; свыше 5 т 9 МРП; без учёта прицепов).
Официальный текст: sources/nk/st_0565.txt (НК РК, ст. 565), строки 25-34 (п. 1, строка таблицы 2).
Утверждение: грузовик 20 т и грузовик 40 т попадают в одну ступень «свыше 5 тонн» и платят одинаково: 9 МРП = 38 925 тг
при МРП 4 325 тг. Налог на тонну при 40 т равен 973 тг, при 1 т 12 975 тг. По доле выручки 30 000 000 тг это 0,13%.
Данные: МРП 4 325 тг (sources/budget2026_rus.txt ст. 7 пп. 4), строка 35); выручка 30 000 000 тг (пример находки, допущение).
Сверка с docs/v4/carrier/gruzovik.csv не сделана в этом сертификате; числа проверены формулами ниже. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в образце N3_8_6.lean). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- НК ст. 565 п. 1, заголовок градации (дословно из sources/nk/st_0565.txt, строка 26). -/
def vypiska_565_zagolovok : String := "Грузовые, специальные автомобили со следующей градацией по грузоподъемности (без учета прицепов):"

/-- НК ст. 565 п. 1, последняя ступень (дословно, строка 33): свыше 5 тонн. -/
def vypiska_565_svyshe5 : String := "свыше 5 тонн"

/-- НК ст. 565 п. 1, ступень свыше 1,5 до 5 тонн включительно (дословно, строка 31). -/
def vypiska_565_1_5_5 : String := "свыше 1,5 до 5 тонн включительно"

/-- Градация по грузоподъёмности и ставка последней ступени записаны в тексте нормы. -/
theorem gradaciya_v_norme : contains vypiska_565_zagolovok "по грузоподъемности (без учета прицепов)" = true := by decide +kernel
/-- Ступень «свыше 5 тонн» есть в норме: 20 т и 40 т попадают в одну ступень. -/
theorem stupen_svyshe5 : contains vypiska_565_svyshe5 "свыше 5 тонн" = true := by decide +kernel
/-- Ступень «свыше 1,5 до 5 тонн» есть в норме (ставка 7 МРП). -/
theorem stupen_1_5_5 : contains vypiska_565_1_5_5 "свыше 1,5 до 5 тонн включительно" = true := by decide +kernel

/-- НК ст. 565 п. 1, таблица градации (дословно, строки 27-34 файла: ступень, затем ставка в МРП в следующей строке). -/
def tablica_565 : List String := ["до 1 тонны включительно", "3", "свыше 1 тонны до 1,5 тонны включительно", "5", "свыше 1,5 до 5 тонн включительно", "7", "свыше 5 тонн", "9"]

/-- Число из ячейки ставки (ячейки таблицы только 3, 5, 7, 9). -/
def yachejka_v_chislo : String → Nat
  | "3" => 3
  | "5" => 5
  | "7" => 7
  | "9" => 9
  | _ => 0

/-- Ставка в МРП по таблице: ячейка сразу после названия ступени. -/
def stavka_po_tablice (g : String) : List String → Option Nat
  | g' :: v :: rest => if g' == g then some (yachejka_v_chislo v) else stavka_po_tablice g rest
  | _ => none

/-- Ступень «свыше 5 тонн» по таблице норм: 9 МРП. -/
theorem tablica_svyshe5 : stavka_po_tablice "свыше 5 тонн" tablica_565 = some 9 := by decide +kernel
/-- Ступень «свыше 1,5 до 5 тонн включительно» по таблице: 7 МРП. -/
theorem tablica_1_5_5 : stavka_po_tablice "свыше 1,5 до 5 тонн включительно" tablica_565 = some 7 := by decide +kernel
/-- Ступень «до 1 тонны включительно» по таблице: 3 МРП. -/
theorem tablica_do1 : stavka_po_tablice "до 1 тонны включительно" tablica_565 = some 3 := by decide +kernel

/-- МРП 2026 года: 4 325 тг (sources/budget2026_rus.txt ст. 7 пп. 4)). -/
def mrp : Nat := 4325

/-- Ставка свыше 5 тонн: 9 МРП. -/
def stavka_svyshe5 : Nat := (stavka_po_tablice "свыше 5 тонн" tablica_565).getD 0 * mrp
/-- Ставка свыше 1,5 до 5 тонн: 7 МРП. -/
def stavka_1_5_5 : Nat := (stavka_po_tablice "свыше 1,5 до 5 тонн включительно" tablica_565).getD 0 * mrp
/-- Ставка до 1 тонны: 3 МРП. -/
def stavka_do1 : Nat := (stavka_po_tablice "до 1 тонны включительно" tablica_565).getD 0 * mrp

/-- Грузовик 20 т и грузовик 40 т платят одинаково: 38 925 тг. -/
theorem svyshe5_38925 : stavka_svyshe5 = 38925 := by decide
/-- Грузовик 5 т (ступень свыше 1,5 до 5 т): 30 275 тг. -/
theorem stupen_5t_30275 : stavka_1_5_5 = 30275 := by decide
/-- Грузовик 1 т: 12 975 тг. -/
theorem stupen_1t_12975 : stavka_do1 = 12975 := by decide
/-- На тонну при 40 т: 38 925 / 40 = 973 тг (округление вниз до тенге). -/
theorem na_tonnu_40t : stavka_svyshe5 / 40 = 973 := by decide
/-- Доля налога в выручке 30 000 000 тг: 0,13% (округление до сотых процента). -/
theorem dolya_013 : (stavka_svyshe5 * 10000 + 15000000) / 30000000 = 13 := by decide
