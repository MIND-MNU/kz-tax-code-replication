/-! Сертификат находки Н4.T1-2 (реестр docs/v4/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: НК ст. 197 п. 1 (апелляционную комиссию создаёт уполномоченный орган, её состав и положение определяет уполномоченный орган), ст. 192 п. 1, ст. 199 п. 1.
Официальный текст: sources/nk/st_0197.txt (НК РК 2025, ст. 197 п. 1), строки 1-4 файла.
Утверждение: в п. 1 ст. 197 комиссию создаёт и её состав определяет тот же уполномоченный орган, который выносит уведомление; никакого требования о независимости членов комиссии от проверявших в п. 1 нет. Слово «независим» в тексте ст. 197 не встречается (проверено по всему файлу st_0197.txt; в сертификат входит п. 1, на котором основан вывод).
Данные: нет числовых данных; находка о пробеле в гарантиях независимости по TADAT P7-23 (Field Guide 2019, табл. 24) в сертификат не входит. -/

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

/-- НК ст. 197 п. 1, создание комиссии, дословно. -/
def vypiska_197_1_sozdanie : String := "Для рассмотрения жалобы на уведомление о результатах налоговой проверки уполномоченный орган создает апелляционную комиссию."

/-- НК ст. 197 п. 1, состав и положение, дословно. -/
def vypiska_197_1_sostav : String := "Состав и положение об апелляционной комиссии определяются уполномоченным органом."

/-- Комиссию создаёт уполномоченный орган. -/
theorem komissiya_uporyadochena : contains vypiska_197_1_sozdanie "уполномоченный орган создает апелляционную комиссию" = true := by decide +kernel
/-- Состав определяет тот же уполномоченный орган. -/
theorem sostav_opredelyaet_organ : contains vypiska_197_1_sostav "Состав и положение об апелляционной комиссии определяются уполномоченным органом" = true := by decide +kernel
/-- В п. 1 ст. 197 нет слова «независим»: требования о независимости от проверявших нет. -/
theorem net_nezavisimosti : contains vypiska_197_1_sozdanie "независим" = false := by decide +kernel
theorem net_nezavisimosti_sostav : contains vypiska_197_1_sostav "независим" = false := by decide +kernel
