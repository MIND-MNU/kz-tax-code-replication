/-! Сертификат смысловой отсылки (этап 11, Б3-15 п. 3, строка Н2.5-1 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 541 п. 1.
Куда ведёт текст: ст. 536 п. 3 (нет).
Куда должна вести по смыслу: ст. 537 п. 4 (по смыслу).
Выписка цели по тексту: абзац и подпункты из sources/nk/st_0536.txt; предмет по смыслу: начало абзаца из sources/nk/st_0537.txt. Скрипт scripts/gen_smysl_vypiski.py.
Реестр: docs/v2/nahodki.md. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/
set_option maxRecDepth 100000
/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/
def vypiska_celi_tekst : List String :=
  [ "Статья 536. Перечень подакцизных товаров" ]

/-- Предмет цели по смыслу: начало нужного абзаца. -/
def predmet_smysl : String := "4. На все виды спирта и вино наливом (виноматериал) ставки акциза дифференцируются в зависимости от целей даль"

def predmet_tekst : String := "Статья 536. Перечень подакцизных товаров"
theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide
/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/
theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide
/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/
theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide
