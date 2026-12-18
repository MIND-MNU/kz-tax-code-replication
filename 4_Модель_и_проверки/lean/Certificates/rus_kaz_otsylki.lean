/-! Сертификат дефекта текста (этап 11, Б3-12, Б3-14). Чистый Lean 4, без Mathlib.
Отсылки, верные в русском тексте и неверные в казахском. Выписка нумерации целей:
 - НК ст. 15 п. 2: подпункты 1)-9) (подпункта 19) нет), ст. 592 п. 5 пп. 1) в казахском тексте: «19) тармақшасында»;
 - СК ст. 255: один абзац без нумерованных пунктов (пункта 5 нет), СК ст. 40 в казахском тексте: «255-бабының 5-тармағында» (рус: ст. 256 п. 5).
Источник: sources/nk2025_rus.txt, sources/nk2025_kaz.txt, sources/social_rus.txt, sources/social_kaz.txt; Н3.4-20. -/

def podpunkty_nk15_p2 : List Nat := [1, 2, 3, 4, 5, 6, 7, 8, 9]
theorem nk592_kaz_net_cely : 19 ∉ podpunkty_nk15_p2 := by decide
theorem nk592_rus_cel_est : 9 ∈ podpunkty_nk15_p2 := by decide

def punkty_sk255 : List Nat := []
theorem sk40_kaz_net_cely : 5 ∉ punkty_sk255 := by decide
