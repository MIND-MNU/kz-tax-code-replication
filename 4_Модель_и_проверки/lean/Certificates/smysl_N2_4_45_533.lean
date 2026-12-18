/-! Сертификат смысловой отсылки (этап 11, Б3-15 п. 3, строка Н2-4-45 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 533 п. 3.
Куда ведёт текст: ст. 532 п. 3 пп. 1) (основания отзыва заявления).
Куда должна вести по смыслу: ст. 532 п. 4 пп. 1) (метод удаления).
Выписка цели по тексту: абзац и подпункты из sources/nk/st_0532.txt; предмет по смыслу: начало абзаца из sources/nk/st_0532.txt. Скрипт scripts/gen_smysl_vypiski.py.
Реестр: docs/v2/nahodki.md. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/
set_option maxRecDepth 100000
/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/
def vypiska_celi_tekst : List String :=
  [ "1) ошибочного представления заявления о ввозе товаров и уплате косвенных налогов;" ]

/-- Предмет цели по смыслу: начало нужного абзаца. -/
def predmet_smysl : String := "1) удаления из центрального узла системы приема и обработки налоговой отчетности, который применяется по заявл"

def predmet_tekst : String := "1) ошибочного представления заявления о ввозе товаров и уплате косвенных налогов;"
theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide
/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/
theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide
/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/
theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide
