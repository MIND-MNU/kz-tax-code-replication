/-! Сертификат смысловой отсылки (этап 11, Б3-101 п. 2, строка Н3.2-16 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 692 п. 9 пп. 4) ч. 2.
Куда ведёт текст: ст. 439.
Куда должна вести по смыслу: ст. 440 п. 6.
Выписка цели по тексту: абзац и подпункты из sources/nk/st_0439.txt; предмет по смыслу: начало абзаца из sources/nk/st_0440.txt. Скрипт scripts/gen_smysl_b3101.py.
Реестр: docs/v3/nahodki.md. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/

set_option maxRecDepth 100000

/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/
def vypiska_celi_tekst : List String :=
  [ "Статья 439. Определение суммы облагаемого дохода физического лица у источника выплаты" ]

/-- Предмет цели по смыслу: начало нужного абзаца. -/
def predmet_smysl : String := "6. Юридическое лицо – резидент своим решением вправе признать одновременное исполнение обязанности своим струк"

def predmet_tekst : String := "Статья 439. Определение суммы облагаемого дохода физического лица у источника выплаты"
theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide
/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/
theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide
/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/
theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide
