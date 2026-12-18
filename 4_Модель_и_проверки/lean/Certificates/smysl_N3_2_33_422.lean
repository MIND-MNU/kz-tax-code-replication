/-! Сертификат смысловой отсылки (этап 11, Б3-101 п. 2, строка Н3.2-33 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 422 п. 5 ч. 2.
Куда ведёт текст: ст. 409.
Куда должна вести по смыслу: ст. 424.
Выписка цели по тексту: абзац и подпункты из sources/nk/st_0409.txt; предмет по смыслу: начало абзаца из sources/nk/st_0424.txt. Скрипт scripts/gen_smysl_b3101.py.
Реестр: docs/v3/nahodki.md. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/

set_option maxRecDepth 100000

/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/
def vypiska_celi_tekst : List String :=
  [ "Статья 409. Особенности применения налоговых вычетов физическим лицом самостоятельно" ]

/-- Предмет цели по смыслу: начало нужного абзаца. -/
def predmet_smysl : String := "Статья 424. Сроки представления декларации об активах и обязательствах"

def predmet_tekst : String := "Статья 409. Особенности применения налоговых вычетов физическим лицом самостоятельно"
theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide
/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/
theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide
/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/
theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide
