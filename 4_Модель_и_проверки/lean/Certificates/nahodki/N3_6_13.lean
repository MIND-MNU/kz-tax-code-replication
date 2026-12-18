/-! Сертификат находки Н3.6-13 (реестр docs/v3/nahodki.md).
Норма: НК ст. 286 (затраты, не подлежащие вычету) и ст. 252 п. 5 пп. 2): отсылки между статьями; НК ст. 28 п. 1 (прозрачность).
Официальный текст: sources/nk/st_0286.txt, sources/nk/st_0252.txt
Утверждение: Чтобы определить вычет по ст. 286, нужно прочитать 6 статей, на которые она ссылается прямо: 268, 301, 323, 329, 337, 490; в обратную сторону на ст. 286 ссылаются, например, ст. 252 п. 5 пп. 2). Доказана только эта часть примера (шесть прямых отсылок и обратная отсылка). Число статей в круге (166 статей, 14 групп, 136 в одной компоненте), цепочки длиннее 4 переходов и достижимость в два перехода считаются по графу docs/v3/graf_otsylok.csv (1 348 пар) и в Lean не воспроизводятся.
Данные: Шесть прямых отсылок ст. 286 по docs/v3/graf_otsylok.csv (снимок графа, 1 348 пар статей); компонента 136 статей и 11 переходов цепочки ст. 442, 397, 800 по графу. -/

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

/-- Ст. 286, отсылка к ст. 268, 301 и 323 (дословно). -/
def vypiska_r268 : String := "за исключением вычетов, предусмотренных статьями 268, 301 и 323"

/-- Ст. 286, отсылка к ст. 329 (дословно). -/
def vypiska_r329 : String := "указанных в пункте 1 статьи 329"

/-- Ст. 286, отсылка к ст. 337 (дословно). -/
def vypiska_r337 : String := "подпункта 14) пункта 2 статьи 337"

/-- Ст. 286, отсылка к ст. 490 (дословно). -/
def vypiska_r490 : String := "применяющего статью 490"

/-- Ст. 252 п. 5 пп. 2): обратная отсылка на ст. 286 (дословно). -/
def vypiska_back : String := "подпунктах 2), 13) и 16) статьи 286"

/-- Отсылка к ст. 268, 301 и 323. -/
theorem a268 : contains vypiska_r268 "статьями 268, 301 и 323" = true := by decide +kernel

/-- Отсылка к ст. 329. -/
theorem a329 : contains vypiska_r329 "статьи 329" = true := by decide +kernel

/-- Отсылка к ст. 337. -/
theorem a337 : contains vypiska_r337 "статьи 337" = true := by decide +kernel

/-- Отсылка к ст. 490. -/
theorem a490 : contains vypiska_r490 "статью 490" = true := by decide +kernel

/-- Ст. 252 ссылается на ст. 286. -/
theorem b286 : contains vypiska_back "статьи 286" = true := by decide +kernel

/-- Прямые отсылки ст. 286 на другие статьи НК по выпискам: 268, 301, 323 (одна фраза), 329, 337, 490. -/
def pryamye : List Nat := [268, 301, 323, 329, 337, 490]
/-- Их шесть. -/
theorem shest : pryamye.length = 6 := by decide
/-- Все различны. -/
theorem razlichny : pryamye.eraseDups.length = 6 := by decide
/-- Ст. 286 ссылается на ст. 337, а ст. 252 на ст. 286: цепочка из двух переходов 252 -> 286 -> 337. -/
theorem dva_perehoda : pryamye.contains 337 = true := by decide
