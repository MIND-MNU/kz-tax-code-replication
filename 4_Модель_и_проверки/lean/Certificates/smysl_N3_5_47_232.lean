/-! Сертификат смысловой отсылки (этап 11, Б3-101 п. 2, строка Н3.5-47 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 232 п. 4 пп. 2).
Куда ведёт текст: ст. 232 п. 3.
Куда должна вести по смыслу: ст. 232 п. 2.
Выписка цели по тексту: абзац и подпункты из sources/nk/st_0232.txt; предмет по смыслу: начало абзаца из sources/nk/st_0232.txt. Скрипт scripts/gen_smysl_b3101.py.
Реестр: docs/v3/nahodki.md. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/

set_option maxRecDepth 100000

/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/
def vypiska_celi_tekst : List String :=
  [ "3. Уполномоченный орган вправе требовать у лица представления дополнительных документов, необходимых для прове" ]

/-- Предмет цели по смыслу: начало нужного абзаца. -/
def predmet_smysl : String := "2. В заявлении указываются обстоятельства, на которых основаны требования лица."

def predmet_tekst : String := "3. Уполномоченный орган вправе требовать у лица представления дополнительных документов, необходимых для прове"
theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide
/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/
theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide
/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/
theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide
