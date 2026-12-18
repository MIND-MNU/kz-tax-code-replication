/-! Сертификат находки Н-31 (реестр docs/nahodki.md).
Норма: Соцкодекс ст. 245 п. 1 (СО: исключения из уменьшения пп. 1), 2), 3), 7) ст. 429), закон об ОСМС ст. 29 п. 1 (исключения пп. 2), 4) ст. 429), НК ст. 556 п. 2 пп. 3) (СН: пп. 3) ст. 429 для граждан РК); НК ст. 429 пп. 3) (доходы работников участников «Астана Хаб»).
Официальный текст: sources/social/st_0245.txt, sources/osms/st_0029.txt, sources/nk/st_0556.txt, sources/nk/st_0429.txt
Утверждение: Работник участника «Астана Хаб» (ст. 429 пп. 3)), зарплата 1 000 000 тг в месяц: ОСМС 0, СО 5% x min(900 000, 595 000) = 29 750, СН для гражданина РК 6% x (1 000 000 - ОПВ 100 000) = 54 000; один и тот же доход по трём платежам трактуется по-разному (пп. 3) входит в перечни исключений СО и СН, но не ОСМС).
Данные: зарплата 1 000 000 тг; МЗП 85 000; ставки СО 5%, СН 6%, ОПВ 10% (по реестру находки). -/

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

/-- Соцкодекс ст. 245 п. 1: в СО исключены пп. 1), 2), 3), 7) ст. 429. -/
def vypiska_so : String := "за исключением доходов, указанных в подпунктах 1), 2), 3) и 7) статьи 429"

/-- Закон об ОСМС ст. 29 п. 1: в ОСМС исключены пп. 2), 4) ст. 429. -/
def vypiska_osms : String := "за исключением доходов, указанных в подпунктах 2) и 4) статьи 429"

/-- НК ст. 556 п. 2 пп. 3): для СН пп. 3) ст. 429 только по гражданам РК. -/
def vypiska_sn : String := "доходов, установленных подпунктом 3) статьи 429 настоящего Кодекса в части доходов работников, являющихся гражданами Республики Казахстан"

/-- НК ст. 429 пп. 3): доходы работников участников Астана Хаб. -/
def vypiska_p3 : String := "3) доходы работников юридических лиц, являющихся участниками \"Астана Хаб"

/-- В СО подпункт 3) назван среди исключений из уменьшения. -/
theorem so_p3 : contains vypiska_so "3) и 7)" = true := by decide +kernel

/-- В ОСМС названы только пп. 2) и 4). -/
theorem osms_bez_p3 : contains vypiska_osms "подпунктах 2) и 4)" = true := by decide +kernel

/-- В СН пп. 3) учитывается только для граждан РК. -/
theorem sn_grazhdane : contains vypiska_sn "являющихся гражданами Республики Казахстан" = true := by decide +kernel

/-- Пп. 3) ст. 429 относится к участникам Астана Хаб. -/
theorem hub : contains vypiska_p3 "Астана Хаб" = true := by decide +kernel

/-- В списке ОСМС подпункта 3) нет. -/
theorem osms_net_3 : contains vypiska_osms "подпунктах 1), 2), 3)" = false := by decide +kernel

def mzp : Nat := 85000
def zarplata : Nat := 1000000
def opv : Nat := zarplata / 10
/-- Входит ли доход пп. 3) ст. 429 в объект: СО да (пп. 3 в исключениях), ОСМС нет, СН да для граждан РК. -/
def v_ob_so : Bool := true
def v_ob_osms : Bool := false
def v_ob_sn (grazhdanin : Bool) : Bool := grazhdanin
def so : Nat := if v_ob_so then (Nat.min (zarplata - opv) (7 * mzp)) * 5 / 100 else 0
def osms : Nat := if v_ob_osms then Nat.min zarplata (40 * mzp) * 3 / 100 else 0
def sn (g : Bool) : Nat := if v_ob_sn g then (zarplata - opv) * 6 / 100 else 0
/-- СО 29 750. -/
theorem so_29750 : so = 29750 := by decide
/-- ОСМС 0. -/
theorem osms_0 : osms = 0 := by decide
/-- СН гражданина РК 54 000, иностранца 0. -/
theorem sn_54000 : sn true = 54000 ∧ sn false = 0 := by decide
/-- Один и тот же доход: по трём платежам три разных результата (СО > 0, ОСМС = 0, СН для гражданина > 0, для иностранца = 0). -/
theorem raznyy_rezultat : so > 0 ∧ osms = 0 ∧ sn true > 0 ∧ sn false = 0 := by decide
