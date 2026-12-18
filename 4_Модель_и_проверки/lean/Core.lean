/-! Доказательства о ядре модели. Суммы в тенге (Nat), ставки в процентах, налог хранится в сотых тенге (x100).
    Нормы: НК ст. 363 пп. 1), 3), 4); Соцкодекс ст. 249; НК ст. 556 п. 3; НК ст. 718, 720; Соцкодекс ст. 101-1. -/

/-- Шкала НК ст. 363 пп. 1): lo% до T включительно, свыше lo% с T + hi% с превышения. Результат x100. -/
def scale (T lo hi x : Nat) : Nat :=
  if x ≤ T then lo * x else lo * T + hi * (x - T)

/-- 1. Налог не убывает с ростом дохода (монотонность шкалы). -/
theorem scale_mono (T lo hi : Nat) (h : lo ≤ hi) {x y : Nat} (hxy : x ≤ y) :
    scale T lo hi x ≤ scale T lo hi y := by
  unfold scale
  by_cases h1 : x ≤ T <;> by_cases h2 : y ≤ T <;> simp only [h1, h2, ite_true, ite_false]
  · exact Nat.mul_le_mul_left lo hxy
  · have : lo * x ≤ lo * T := Nat.mul_le_mul_left lo h1
    omega
  · omega
  · have : hi * (x - T) ≤ hi * (y - T) := Nat.mul_le_mul_left hi (by omega)
    omega

/-- 2. Непрерывность на пороге: у порога нет скачка (значение справа от порога стремится к значению в пороге). -/
theorem scale_continuous_at (T lo hi : Nat) : scale T lo hi T = lo * T := by
  simp [scale]

theorem scale_just_above (T lo hi : Nat) : scale T lo hi (T + 1) = lo * T + hi := by
  have e : T + 1 - T = 1 := by omega
  unfold scale
  rw [if_neg (by omega), e]; omega

/-- 3. Предельная ставка не выше hi (15%): прирост налога не больше hi x прирост дохода. -/
theorem scale_marginal (T lo hi : Nat) (h : lo ≤ hi) {x y : Nat} (hxy : x ≤ y) :
    scale T lo hi y ≤ scale T lo hi x + hi * (y - x) := by
  unfold scale
  obtain ⟨d, rfl⟩ := Nat.exists_eq_add_of_le hxy
  have e : x + d - x = d := by omega
  rw [e]
  by_cases h1 : x ≤ T <;> by_cases h2 : x + d ≤ T <;> simp only [h1, h2, ite_true, ite_false]
  · have : lo * (x + d) = lo * x + lo * d := Nat.mul_add lo x d
    have : lo * d ≤ hi * d := Nat.mul_le_mul_right d h
    omega
  · obtain ⟨a, ha⟩ := Nat.exists_eq_add_of_le h1
    have e2 : x + d - T = d - a := by omega
    have : lo * T = lo * x + lo * a := by rw [ha]; exact Nat.mul_add lo x a
    have : lo * a ≤ hi * a := Nat.mul_le_mul_right a h
    have : hi * d = hi * a + hi * (d - a) := by
      rw [← Nat.mul_add]; congr 1; omega
    rw [e2]; omega
  · omega
  · have : x + d - T = (x - T) + d := by omega
    rw [this, Nat.mul_add]; omega

/-- 4. Налог не больше hi% от дохода. -/
theorem scale_le (T lo hi : Nat) (h : lo ≤ hi) (x : Nat) : scale T lo hi x ≤ hi * x := by
  unfold scale
  by_cases h1 : x ≤ T <;> simp only [h1, ite_true, ite_false]
  · exact Nat.mul_le_mul_right x h
  · have : lo * T ≤ hi * T := Nat.mul_le_mul_right T h
    have : hi * x = hi * T + hi * (x - T) := by
      rw [← Nat.mul_add]; congr 1; omega
    omega

/-- 5. Шкала ИПН для ИП и дивидендов не превышает шкалу работника при одинаковом облагаемом доходе, если порог выше. -/
theorem scale_threshold_order (T1 T2 lo hi : Nat) (h : T1 ≤ T2) (hl : lo ≤ hi) (x : Nat) :
    scale T2 lo hi x ≤ scale T1 lo hi x := by
  unfold scale
  by_cases a : x ≤ T1 <;> by_cases b : x ≤ T2 <;> simp only [a, b, ite_true, ite_false]
  · omega
  · omega
  · obtain ⟨e, he⟩ := Nat.exists_eq_add_of_le (show T1 ≤ x by omega)
    have h3 : lo * x = lo * T1 + lo * e := by rw [he]; exact Nat.mul_add lo T1 e
    have h4 : lo * e ≤ hi * e := Nat.mul_le_mul_right e hl
    have h5 : x - T1 = e := by omega
    rw [h5]; omega
  · have : hi * (x - T1) = hi * (T2 - T1) + hi * (x - T2) := by rw [← Nat.mul_add]; congr 1; omega
    have : lo * T2 = lo * T1 + lo * (T2 - T1) := by rw [← Nat.mul_add]; congr 1; omega
    have : lo * (T2 - T1) ≤ hi * (T2 - T1) := Nat.mul_le_mul_right _ hl
    omega

/-- 6. ОПВ работника не превышает 10% от 50 МЗП (потолок, Соцкодекс ст. 249 п. 1 пп. 1)); доход в тенге, МЗП = m. -/
def opvCapped (m g : Nat) : Nat := 10 * (if g ≤ 50 * m then g else 50 * m)

theorem opv_le_cap (m g : Nat) : opvCapped m g ≤ 10 * (50 * m) := by
  unfold opvCapped; split <;> omega

/-- 7. Социальный налог: ниже порога 14 МРП налог постоянен (НК ст. 556 п. 3), это плато, а не рост. -/
def snBase (mrp b : Nat) : Nat := if 0 < b ∧ b ≤ 14 * mrp then 14 * mrp else b

theorem sn_plateau (mrp a b : Nat) (ha : 0 < a) (ha2 : a ≤ 14 * mrp) (hb : 0 < b) (hb2 : b ≤ 14 * mrp) :
    snBase mrp a = snBase mrp b := by
  unfold snBase; simp [ha, ha2, hb, hb2]

/-- 8. Самозанятый: платежи 4 x 1% не превышают 4% от дохода (Соцкодекс ст. 101-1, НК ст. 720). -/
theorem self_employed_le (g : Nat) : 1 * g + 1 * g + 1 * g + 1 * g ≤ 4 * g := by omega

/-- 9. Обрыв самозанятого (НК ст. 718 п. 2 пп. 3)): режим допустим только при доходе не выше порога, то есть допустимость не монотонна в
    сторону роста дохода: для любого дохода выше порога режим недоступен. -/
def selfEligible (mrp g : Nat) : Prop := g ≤ 300 * mrp

theorem self_cliff (mrp g : Nat) (h : 300 * mrp < g) : ¬ selfEligible mrp g := by
  unfold selfEligible; omega
