/-! Сертификат смысловой отсылки (этап 11, Б3-101 п. 2, строка Н3.5-51 в docs/v3/tekst_smyslovye.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 354 п. 3 ч. 2.
Куда ведёт текст: ст. 683 п. 1 пп. 1).
Куда должна вести по смыслу: ст. 684 п. 1 пп. 1).
Выписка цели по тексту: абзац и подпункты из sources/nk/st_0683.txt; предмет по смыслу: начало абзаца из sources/nk/st_0684.txt. Скрипт scripts/gen_smysl_b3101.py.
Реестр: docs/v3/nahodki.md. Источник: sources/nk/, sources/nk2025_rus.txt. Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/

set_option maxRecDepth 100000

/-- Выписка цели по тексту: первые 110 знаков абзаца и его подпунктов (до 6 строк). -/
def vypiska_celi_tekst : List String :=
  [ "1) не позднее дня выплаты доходов нерезиденту – по начисленным и выплаченным доходам;" ]

/-- Предмет цели по смыслу: начало нужного абзаца. -/
def predmet_smysl : String := "1) по начисленным и выплаченным суммам дохода, кроме случая, указанного в подпункте 3) настоящего пункта, – не"

def predmet_tekst : String := "1) не позднее дня выплаты доходов нерезиденту – по начисленным и выплаченным доходам;"
theorem celi_razlichny : predmet_tekst ≠ predmet_smysl := by decide
/-- Нужного по смыслу абзаца в выписке цели по тексту нет. -/
theorem smysl_ne_v_celi : predmet_smysl ∉ vypiska_celi_tekst := by decide
/-- Предмет по тексту в выписке есть: отсылка формально верна, но ведёт не туда. -/
theorem tekst_v_celi : predmet_tekst ∈ vypiska_celi_tekst := by decide
