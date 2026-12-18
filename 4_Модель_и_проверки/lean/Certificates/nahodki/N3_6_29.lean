/-! Сертификат находки Н3.6-29 (реестр docs/v3/nahodki.md). Чистый Lean 4, без Mathlib.
Норма: Социальный кодекс ст. 135 п. 1 пп. 2) (специальные социальные услуги: объём).
Официальный текст: sources/social/st_0135.txt (русский текст, Налоговый кодекс/кодекс РК, редакция с 01.01.2026, источник adilet.zan.kz), строка 4; sources/social_kaz.txt (казахский текст), строка 2109.
Утверждение: русский пп. 2) говорит только о сверхгарантированном объёме услуг, казахский о гарантированном и сверхгарантированном: объём в русском уже. Суммы нет.
Данные: суммы нет; сравнение двух текстов. -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в rus_kaz_ne_ranee.lean). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Русский текст (дословно из официального файла). -/
def vypiska_rus : String := "2) предоставлять сверхгарантированный объем специальных социальных услуг;"
/-- Казахский текст (дословно из официального файла). -/
def vypiska_kaz : String := "2) арнаулы әлеуметтік қызметтердің кепілдік берілген және кепілдік берілгеннен тыс көлемін көрсетуге;"

/-- Русский пп. 2): только сверхгарантированный объём специальных социальных услуг. -/
theorem rus_est_0 : contains vypiska_rus "сверхгарантированный объем" = true := by decide +kernel
/-- Казахский пп. 2): кепілдік берілген (гарантированный) и кепілдік берілгеннен тыс (сверх гарантированного). -/
theorem kaz_est_0 : contains vypiska_kaz "кепілдік берілген және кепілдік берілгеннен тыс көлемін" = true := by decide +kernel
/-- В русском пп. 2) слов «гарантированный и» (оба объёма) нет. -/
theorem rus_net_0 : contains vypiska_rus "гарантированный и" = false := by decide +kernel
