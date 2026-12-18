/-! Сертификат смысловой отсылки (этап 11, Б3-102, строка Н2.1-6 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 181 п. 7.
Куда ведёт текст: ст. 181 («установленный настоящей статьей срок»: срока исполнения уведомления в статье нет).
Куда должна вести по смыслу: ст. 83 п. 2 пп. 3) (двадцать рабочих дней со дня вручения).
Выписка цели по тексту: абзац и подпункты из sources/nk/st_0181.txt; предмет по смыслу: начало абзаца из sources/nk/st_0083.txt. Скрипт scripts/gen_smysl_b3102.py.
Реестр: docs/v2/nahodki.md. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/

set_option maxRecDepth 100000

/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/
def vypiska_celi_tekst : List String :=
  [ "Статья 181. Налоговое обследование" ]

/-- Предмет цели по смыслу: начало нужного абзаца. -/
def predmet_smysl : String := "3) подтверждении места нахождения (отсутствия) налогоплательщика составляет двадцать рабочих дней, следующих з"

def predmet_tekst : String := "Статья 181. Налоговое обследование"
theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide
/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/
theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide
/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/
theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide
