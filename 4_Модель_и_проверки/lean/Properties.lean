/-! Каталог свойств (пункт 11.33, 11.43), чистый Lean 4 без Mathlib: Nat, omega, simp. Суммы в тенге (Nat), ставки в процентах, налог x100.
    Свойства: неотрицательность и нулевой пол, монотонность по базе, потолки, предельная ставка, обрыв упрощёнки, расхождения форм и закона
    (Н3.7-2: форма 220.00 буквально; Н3.7-4 снята: форма 300.00 строка 025 IV равна ст. 490 п. 4). Проверку компиляции делает основная сессия (NEED_SOURCES.md). -/

namespace NkProps

/-- КПН: ставка r% от (налогооблагаемый доход минус убытки прошлых лет); вычитание в Nat усечённое, то есть нулевой пол
    (НК ст. 345 п. 2, форма 100.00 строка 100.01.054 «если отрицательное значение, указывается 0»). Результат x100. -/
def kpnTax (r base loss : Nat) : Nat := r * (base - loss)

theorem kpn_zero_floor (r b l : Nat) (h : b ≤ l) : kpnTax r b l = 0 := by
  unfold kpnTax
  have : b - l = 0 := by omega
  rw [this]; omega

theorem kpn_mono (r l : Nat) {x y : Nat} (h : x ≤ y) : kpnTax r x l ≤ kpnTax r y l := by
  unfold kpnTax
  exact Nat.mul_le_mul_left r (by omega)

theorem kpn_le_base (r b l : Nat) : kpnTax r b l ≤ r * b := by
  unfold kpnTax
  exact Nat.mul_le_mul_left r (by omega)

/-- Зажим базы взносов между нижней и верхней границей (Соцкодекс ст. 245 п. 2, ст. 249 п. 1 пп. 2): max lo (min x hi). -/
def clampN (lo hi x : Nat) : Nat := max lo (min x hi)

theorem clamp_mono (lo hi : Nat) {x y : Nat} (h : x ≤ y) : clampN lo hi x ≤ clampN lo hi y := by
  unfold clampN; omega

theorem clamp_le_cap (lo hi x : Nat) (h : lo ≤ hi) : clampN lo hi x ≤ hi := by
  unfold clampN; omega

theorem clamp_ge_floor (lo hi x : Nat) : lo ≤ clampN lo hi x := by
  unfold clampN; omega

/-- Взнос с зажатой базы по ставке r%: монотонен и не больше r x потолок. -/
theorem contrib_cap (r lo hi x : Nat) (h : lo ≤ hi) : r * clampN lo hi x ≤ r * hi :=
  Nat.mul_le_mul_left r (clamp_le_cap lo hi x h)

/-- Шкала ИПН ИП и дивидендов (НК ст. 363 пп. 3), 4)): lo% до T, свыше lo% с T плюс hi% с превышения. Результат x100. -/
def scaleP (T lo hi x : Nat) : Nat := if x ≤ T then lo * x else lo * T + hi * (x - T)

/-- Н3.7-2: форма 220.00 буквально умножает всю строку 055 на 10% и на 15% (итог 25%). Закон даёт строго меньше при любом положительном доходе. -/
theorem scale_law_lt_form_literal (T x : Nat) (hx : 0 < x) : scaleP T 10 15 x < 25 * x := by
  unfold scaleP
  split <;> omega

/-- Для дохода до порога форма буквально завышает ровно на 15% дохода. -/
theorem scale_form_overcharge_below (T x : Nat) (h : x ≤ T) : 25 * x - scaleP T 10 15 x = 15 * x := by
  unfold scaleP
  rw [if_pos h]; omega

/-- НК ст. 490 п. 4: НДСдз = (НДСобл - НДСрз - НДСпр) x 80% (в Nat: усечение даёт нулевой пол «нулевое и отрицательное значение не учитывается»). -/
def vatAddLaw (a r p : Nat) : Nat := (a - r - p) * 4 / 5

/-- Форма 300.00, строка 300.00.025 IV: (012 - 025 I - 027 I - 029 В) x 80%, где 012 включает НДС по импорту зачётом (строка 011), а 029 В равна ему. -/
def vatAddForm (a imp r p : Nat) : Nat := ((a + imp) - r - p - imp) * 4 / 5

/-- Н3.7-4 снята только для неотрицательной разницы (hyp: r + p ≤ a). В Nat равенство получается лишь потому, что усечение подставляет нулевой пол закона (В3-55). -/
theorem vat_form_eq_law (a imp r p : Nat) : vatAddForm a imp r p = vatAddLaw a r p := by
  unfold vatAddForm vatAddLaw
  omega

/-- Форма без пола на Int (буквально): ((a + imp) - r - p - imp) x 4 / 5, отрицательное значение не обнуляется. -/
def vatAddFormLit (a imp r p : Int) : Int := ((a + imp) - r - p - imp) * 4 / 5

/-- При r + p ≤ a форма без пола совпадает с законом (закон: (a - r - p) x 4 / 5). -/
theorem vat_formLit_eq_law (a imp r p : Int) (h : r + p ≤ a) :
    vatAddFormLit a imp r p = (a - r - p) * 4 / 5 := by
  unfold vatAddFormLit
  have : (a + imp) - r - p - imp = a - r - p := by omega
  rw [this]

/-- Контрпример В3-55: НДС с реализации 3 000 000, зачёт 2 000 000, превышение 4 000 000: форма даёт -2 400 000 (пол закона 0). Проверка на Mac владельца (Л3). -/
theorem vat_formLit_counter : vatAddFormLit 3000000 0 2000000 4000000 = -2400000 := by
  decide

/-- Упрощёнка (НК ст. 724 п. 1 абз. 2, ст. 726): до порога T налог 4% дохода, после превышения из дохода вычитаются расходы на оплату труда w.
    Результат x100 (ставка 4). -/
def taxS (T w inc : Nat) : Nat := if T < inc then 4 * (inc - w) else 4 * inc

/-- Н3.2-12: обрыв вниз. При расходах на оплату труда w не меньше 2 тенге и не больше порога доход T + 1 даёт налог меньше, чем доход T. -/
theorem simplified_cliff_down (T w : Nat) (h2 : 2 ≤ w) (hw : w ≤ T) : taxS T w (T + 1) < taxS T w T := by
  unfold taxS
  rw [if_pos (by omega), if_neg (by omega)]
  omega

/-- Ниже порога налог монотонен по доходу. -/
theorem simplified_mono_below (T w : Nat) {x y : Nat} (hxy : x ≤ y) (hy : y ≤ T) : taxS T w x ≤ taxS T w y := by
  unfold taxS
  rw [if_neg (by omega), if_neg (by omega)]
  omega

/-- Транспортный налог легковых, ставка в МРП по объёму двигателя (НК ст. 565 п. 1 таблица, строки легковых). -/
def carMrp (cc : Nat) : Nat :=
  if cc ≤ 1100 then 1 else if cc ≤ 1500 then 2 else if cc ≤ 2000 then 3 else if cc ≤ 2500 then 6
  else if cc ≤ 3000 then 9 else if cc ≤ 4000 then 15 else 117

/-- Н3.7-18: на границе 4 000 куб. см ставка растёт с 15 до 117 МРП при +1 куб. см. -/
theorem car_cliff_4000 : carMrp 4000 = 15 ∧ carMrp 4001 = 117 := by
  constructor <;> decide

/-- Ставка в МРП монотонна по объёму двигателя (обрыв есть, убывания нет). -/
theorem carMrp_mono {x y : Nat} (h : x ≤ y) : carMrp x ≤ carMrp y := by
  unfold carMrp
  repeat' split
  all_goals omega

/-- НК ст. 602 п. 1: первая ступень шкалы имущества (0,05% до 2 000 000) и вторая (1 000 + 0,08% с превышения над 2 000 000) сходятся на границе:
    в промилле x10000: 5 x 2 000 000 = 10 000 000 = 10 000 x 1 000. -/
theorem property_scale_continuous_2m : 5 * 2000000 = 10000 * 1000 := by decide

/-- Нерезиденты, НК ст. 682 п. 1 пп. 6): до порога c ставка 5%, свыше 15%; налог (x100) непрерывен на пороге: прирост на +1 тг равен 15. -/
def tierTax (c x : Nat) : Nat := if x ≤ c then 5 * x else 5 * c + 15 * (x - c)

theorem tier_continuous (c : Nat) : tierTax c (c + 1) = tierTax c c + 15 := by
  unfold tierTax
  rw [if_neg (by omega), if_pos (by omega)]
  omega

theorem tier_mono {c x y : Nat} (h : x ≤ y) : tierTax c x ≤ tierTax c y := by
  unfold tierTax
  repeat' split
  all_goals omega

/-- Ступенчатая ставка «до t включительно r1, выше r2» применяется ко всей базе (АНН НК ст. 814, рентный налог на экспорт ст. 749, НДПИ на нефть ст. 778:
    ставка строки ко всей стоимости). Ставки в промилле или процентах (Nat). Это модель одного порога; таблицы с несколькими порогами сводятся к цепочке таких. -/
def stepRate (t r1 r2 p : Nat) : Nat := if p ≤ t then r1 else r2

def stepTax (t r1 r2 b p : Nat) : Nat := stepRate t r1 r2 p * b

/-- Монотонность по цене при r1 <= r2 (так в таблицах АНН, рентного налога). -/
theorem step_rate_mono {t r1 r2 : Nat} (hr : r1 ≤ r2) {x y : Nat} (h : x ≤ y) :
    stepRate t r1 r2 x ≤ stepRate t r1 r2 y := by
  unfold stepRate
  repeat' split
  all_goals omega

/-- Обрыв у порога (Н2-4-29, Р2-4-5 вариант А): при цене t + 1 налог выше налога при цене t ровно на (r2 - r1) x база. -/
theorem step_cliff (t r1 r2 b : Nat) :
    stepTax t r1 r2 b (t + 1) - stepTax t r1 r2 b t = (r2 - r1) * b := by
  unfold stepTax stepRate
  rw [if_neg (by omega), if_pos (by omega)]
  exact (Nat.sub_mul r2 r1 b).symm

/-- Налог по ступенчатой ставке не больше r2 x база. -/
theorem step_tax_le_cap {t r1 r2 : Nat} (hr : r1 ≤ r2) (b p : Nat) : stepTax t r1 r2 b p ≤ r2 * b := by
  unfold stepTax stepRate
  split
  · exact Nat.mul_le_mul_right b hr
  · exact Nat.le_refl _

end NkProps
