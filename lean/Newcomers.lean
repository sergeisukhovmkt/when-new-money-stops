/-
Theorem 2 (i) of "When New Money Stops": above the zero-subscription buffer, a place in line is worth
more than the price for EVERY non-negative path of subscriptions and every line.

Time runs over `t ≥ 0`. Derivatives are right derivatives, so that subscriptions may jump.
-/
import Mathlib

open Set Filter Topology

noncomputable section

namespace Newcomers

/-! ### Two facts about functions with right derivatives -/

/-- A component that is either non-decreasing to first order or strictly above `m` stays above a line through `m`. -/
lemma eventually_above {F : ℝ → ℝ} {F' x m r : ℝ} (hF : HasDerivWithinAt F F' (Ici x) x) (hm : m ≤ F x)
    (h : 0 ≤ F' ∨ m < F x) (hr : 0 < r) : ∀ᶠ z in 𝓝[>] x, m - r * (z - x) < F z := by
  rcases h with h | h
  · have h1 : Tendsto (slope F x) (𝓝[>] x) (𝓝 F') := by
      have := (hF.mono Ioi_subset_Ici_self)
      rwa [hasDerivWithinAt_iff_tendsto_slope' (by simp)] at this
    have h2 : ∀ᶠ z in 𝓝[>] x, -r < slope F x z := h1.eventually (lt_mem_nhds (by linarith))
    filter_upwards [h2, self_mem_nhdsWithin] with z hz hzx
    have hpos : 0 < z - x := sub_pos.mpr hzx
    rw [slope_def_field, lt_div_iff₀ hpos] at hz
    linarith
  · have h1 : Tendsto F (𝓝[>] x) (𝓝 (F x)) := (hF.continuousWithinAt).mono_left (nhdsWithin_mono _ Ioi_subset_Ici_self)
    filter_upwards [h1.eventually (lt_mem_nhds h), self_mem_nhdsWithin] with z hz hzx
    have hpos : 0 < z - x := sub_pos.mpr hzx
    nlinarith [mul_pos hr hpos]

/-- The minimum of two functions does not fall if, at each date, every component that attains it has a non-negative right derivative. -/
lemma min_mono {N G N' G' : ℝ → ℝ} (cN : ContinuousOn N (Ici 0)) (cG : ContinuousOn G (Ici 0))
    (dN : ∀ t, 0 ≤ t → HasDerivWithinAt N (N' t) (Ici t) t) (dG : ∀ t, 0 ≤ t → HasDerivWithinAt G (G' t) (Ici t) t)
    (hN : ∀ t, 0 ≤ t → N t ≤ G t → 0 ≤ N' t) (hG : ∀ t, 0 ≤ t → G t ≤ N t → 0 ≤ G' t)
    {s t : ℝ} (hs : 0 ≤ s) (hst : s ≤ t) : min (N s) (G s) ≤ min (N t) (G t) := by
  refine le_of_forall_pos_le_add fun ε hε => ?_
  -- compare `-min` with a line of small positive slope
  set d := ε / (t - s + 1) with hd
  have hts : 0 < t - s + 1 := by linarith
  have hdpos : 0 < d := div_pos hε hts
  have key := image_le_of_liminf_slope_right_lt_deriv_boundary' (f := fun x => -min (N x) (G x)) (f' := fun _ => 0)
    (a := s) (b := t) (B := fun x => -min (N s) (G s) + d * (x - s)) (B' := fun _ => d)
    ((continuous_min.comp_continuousOn (cN.prodMk cG)).neg.mono (fun x hx => hs.trans hx.1)) ?_ (by simp) (by fun_prop) ?_ (fun x _ _ => hdpos) (right_mem_Icc.mpr hst)
  · have h1 : d * (t - s) ≤ ε := by
      rw [hd, div_mul_eq_mul_div, div_le_iff₀ hts]; nlinarith
    linarith
  · intro x hx r hr
    have hx0 : 0 ≤ x := hs.trans hx.1
    have e1 := eventually_above (dN x hx0) (min_le_left (N x) (G x))
      (by by_cases h : N x ≤ G x
          · exact Or.inl (hN x hx0 h)
          · exact Or.inr (by rw [min_eq_right (le_of_not_ge h)]; exact lt_of_not_ge h)) hr
    have e2 := eventually_above (dG x hx0) (min_le_right (N x) (G x))
      (by by_cases h : G x ≤ N x
          · exact Or.inl (hG x hx0 h)
          · exact Or.inr (by rw [min_eq_left (le_of_not_ge h)]; exact lt_of_not_ge h)) hr
    refine Eventually.frequently ?_
    filter_upwards [e1, e2, self_mem_nhdsWithin] with z h1 h2 hz
    have hpos : 0 < z - x := sub_pos.mpr hz
    rw [slope_def_field, div_lt_iff₀ hpos]
    have := lt_min h1 h2
    linarith
  · intro x _
    have : HasDerivAt (fun x => -min (N s) (G s) + d * (x - s)) d x := by
      simpa using (((hasDerivAt_id x).sub_const s).const_mul d).const_add (-min (N s) (G s))
    exact this.hasDerivWithinAt

/-- A function with non-negative right derivatives from `s` on does not fall. -/
lemma mono_right {F F' : ℝ → ℝ} (cF : Continuous F) {s t : ℝ} (hst : s ≤ t)
    (dF : ∀ x, s ≤ x → HasDerivWithinAt F (F' x) (Ici x) x) (h : ∀ x, s ≤ x → x < t → 0 ≤ F' x) : F s ≤ F t := by
  have key := image_le_of_liminf_slope_right_le_deriv_boundary (f := fun x => -F x) (a := s) (b := t)
    (B := fun _ => -F s) (B' := fun _ => 0) cF.neg.continuousOn le_rfl continuousOn_const
    (fun x _ => hasDerivWithinAt_const _ _ _)
    (fun x hx r hr => (dF x hx.1).neg.liminf_right_slope_le (by have := h x hx.1 hx.2; linarith))
    (right_mem_Icc.mpr hst)
  simpa using key

/-! ### The fund -/

/-- Primitives: cap, excess return, par repayments, cost of raising cash, overstatement of marks. -/
structure Fund where
  κ : ℝ
  μ : ℝ
  m : ℝ
  β : ℝ
  δ : ℝ
  hm : 0 ≤ m
  hβ : 0 < β
  hδ : 0 ≤ δ

namespace Fund
variable (f : Fund)
def η : ℝ := (1 + f.β) * (1 + f.δ) - 1
def ν : ℝ := f.μ + f.β * f.m
def m1 : ℝ := f.m / (1 + f.δ)
def μh : ℝ := f.μ - f.δ * f.m1
def k : ℝ := f.κ - f.m1
def b : ℝ := f.k + f.μh
def θ : ℝ := f.m1 - f.μh
def s : ℝ := f.η * f.κ - f.ν

lemma m_eq : f.m = f.m1 * (1 + f.δ) := by
  have : (1 + f.δ) ≠ 0 := by linarith [f.hδ]
  unfold m1; field_simp
lemma η_pos : 0 < f.η := by unfold η; nlinarith [f.hβ, f.hδ, mul_nonneg f.hβ.le f.hδ]
lemma m1_nonneg : 0 ≤ f.m1 := div_nonneg f.hm (by linarith [f.hδ])
lemma ν_eq : f.ν = f.μh + f.η * f.m1 := by
  have h := f.m_eq
  unfold ν μh η
  calc f.μ + f.β * f.m = f.μ + f.β * (f.m1 * (1 + f.δ)) := by rw [← h]
    _ = _ := by ring
lemma s_eq : f.s = f.η * f.k - f.μh := by unfold s k; rw [ν_eq]; ring
lemma θ_eq : f.θ = f.κ - f.b := by unfold θ b k; ring
/-- `κ + μ - m = b`: the growth rate of assets while cash is paid out. -/
lemma growth : f.κ + f.μ - f.m = f.b := by
  have h := f.m_eq
  unfold b k μh
  calc f.κ + f.μ - f.m = f.κ + f.μ - f.m1 * (1 + f.δ) := by rw [← h]
    _ = _ := by ring

/-- Standing assumptions: positive net excess return and a cap above the floor `ν / η`. -/
structure Ok : Prop where
  μh_pos : 0 < f.μh
  cap_above_floor : f.ν / f.η < f.κ

variable {f}
lemma Ok.s_pos (h : f.Ok) : 0 < f.s := by
  have := (div_lt_iff₀ f.η_pos).mp h.cap_above_floor
  unfold s; linarith
lemma Ok.k_pos (h : f.Ok) : 0 < f.k := by
  have h1 := h.s_pos; rw [f.s_eq] at h1
  have h2 : 0 < f.η * f.k := by linarith [h.μh_pos]
  exact (pos_iff_pos_of_mul_pos h2).mp f.η_pos
lemma Ok.b_pos (h : f.Ok) : 0 < f.b := by unfold b; linarith [h.k_pos, h.μh_pos]
lemma Ok.κ_pos (h : f.Ok) : 0 < f.κ := by
  have := h.k_pos; unfold k at this; linarith [f.m1_nonneg]
lemma Ok.κs_pos (h : f.Ok) : 0 < f.κ + f.s := by linarith [h.κ_pos, h.s_pos]

variable (f)
/-- Loss of a place in line per unit of assets once the cash is gone. -/
def X : ℝ := f.s / (f.κ + f.s)
/-- Quarters for which cash `y` per unit of assets lasts. -/
def surv (y : ℝ) : ℝ := Real.log (1 + f.b * y / f.k) / f.b
/-- The critical time `T*` of the paper, computed without subscriptions. -/
def Tstar : ℝ := if f.θ = 0 then f.s / (f.μh * (f.κ + f.s)) else Real.log (1 + f.θ * f.s / (f.μh * (f.κ + f.s))) / f.θ
/-- `∫₀ᵀ e^{-θ r} dr`. -/
def Φ (T : ℝ) : ℝ := ∫ r in (0 : ℝ)..T, Real.exp (-f.θ * r)
/-- `(W - p) / a` in a full line without subscriptions when the cash lasts `T`. -/
def g (T : ℝ) : ℝ := f.μh * f.Φ T - Real.exp (-f.θ * T) * f.X
def v (y : ℝ) : ℝ := f.g (f.surv y)

lemma Φ_deriv (T : ℝ) : HasDerivAt f.Φ (Real.exp (-f.θ * T)) T := by
  have hc : Continuous fun r : ℝ => Real.exp (-f.θ * r) := by fun_prop
  exact intervalIntegral.integral_hasDerivAt_right (hc.intervalIntegrable _ _) (hc.stronglyMeasurableAtFilter _ _) hc.continuousAt
lemma Φ_eq (T : ℝ) : f.θ * f.Φ T = 1 - Real.exp (-f.θ * T) := by
  have h : ∀ x ∈ uIcc (0 : ℝ) T, HasDerivAt (fun r => -Real.exp (-f.θ * r)) (f.θ * Real.exp (-f.θ * x)) x := by
    intro x _
    have := (((hasDerivAt_id x).const_mul (-f.θ)).exp).neg
    simp only [id, mul_one] at this
    convert this using 1; ring
  have hc : Continuous fun r : ℝ => f.θ * Real.exp (-f.θ * r) := by fun_prop
  have := intervalIntegral.integral_eq_sub_of_hasDerivAt h (hc.intervalIntegrable _ _)
  rw [intervalIntegral.integral_const_mul] at this
  unfold Φ; rw [this]; simp; ring

variable {f}
lemma Ok.X_pos (h : f.Ok) : 0 < f.X := div_pos h.s_pos h.κs_pos
lemma Ok.X_lt (h : f.Ok) : f.X < 1 := by unfold X; rw [div_lt_one h.κs_pos]; linarith [h.κ_pos]
lemma Ok.X_mul (h : f.Ok) : f.X * (f.κ + f.s) = f.s := div_mul_cancel₀ _ h.κs_pos.ne'
/-- The slope of `g` is positive; this is `k ν / (κ + s)`. -/
lemma Ok.slope_pos (h : f.Ok) : 0 < f.μh + f.θ * f.X := by
  have e : (f.μh + f.θ * f.X) * (f.κ + f.s) = f.k * (f.μh + f.η * f.m1) := by
    have hx := h.X_mul
    calc (f.μh + f.θ * f.X) * (f.κ + f.s) = f.μh * (f.κ + f.s) + f.θ * (f.X * (f.κ + f.s)) := by ring
      _ = f.μh * (f.κ + f.s) + f.θ * f.s := by rw [hx]
      _ = _ := by rw [f.s_eq]; unfold θ k; ring
  have r : 0 < f.k * (f.μh + f.η * f.m1) :=
    mul_pos h.k_pos (by linarith [h.μh_pos, mul_nonneg f.η_pos.le f.m1_nonneg])
  rw [← e] at r
  exact (pos_iff_pos_of_mul_pos r).mpr h.κs_pos

lemma g_deriv (T : ℝ) : HasDerivAt f.g (Real.exp (-f.θ * T) * (f.μh + f.θ * f.X)) T := by
  have h1 := (f.Φ_deriv T).const_mul f.μh
  have h2 := ((((hasDerivAt_id T).const_mul (-f.θ)).exp).mul_const f.X)
  exact (h1.sub h2).congr_deriv (by simp only [id, mul_one]; ring)
/-- The derivative of `g` written through `g` itself: `g' = μ̂ - θ g`. -/
lemma g_ode (T : ℝ) : Real.exp (-f.θ * T) * (f.μh + f.θ * f.X) = f.μh - f.θ * f.g T := by
  have := f.Φ_eq T
  unfold g
  have e : f.θ * (f.μh * f.Φ T - Real.exp (-f.θ * T) * f.X) = f.μh * (f.θ * f.Φ T) - f.θ * (Real.exp (-f.θ * T) * f.X) := by ring
  rw [e, this]; ring

lemma Ok.surv_deriv (h : f.Ok) {y : ℝ} (hy : 0 ≤ y) : HasDerivAt f.surv (1 / (f.k + f.b * y)) y := by
  have hk := h.k_pos; have hb := h.b_pos
  have hp : 0 < 1 + f.b * y / f.k := by positivity
  have hq : 0 < f.k + f.b * y := by positivity
  have h1 : HasDerivAt (fun y => 1 + f.b * y / f.k) (f.b / f.k) y := by
    simpa using ((((hasDerivAt_id y).const_mul f.b).div_const f.k).const_add 1)
  have h2 := (h1.log hp.ne').div_const f.b
  exact h2.congr_deriv (by field_simp)

/-- `v` solves the value equation of the fund without subscriptions, with a positive slope. -/
lemma Ok.v_deriv (h : f.Ok) {y : ℝ} (hy : 0 ≤ y) :
    ∃ v', HasDerivAt f.v v' y ∧ 0 < v' ∧ (f.k + f.b * y) * v' = f.μh - f.θ * f.v y := by
  have hq : 0 < f.k + f.b * y := by have := h.k_pos; have := h.b_pos; positivity
  refine ⟨_, (g_deriv (f := f) (f.surv y)).comp y (h.surv_deriv hy), ?_, ?_⟩
  · exact mul_pos (mul_pos (Real.exp_pos _) h.slope_pos) (by positivity)
  · rw [g_ode]; unfold v; field_simp
lemma v_zero : f.v 0 = -f.X := by simp [v, g, surv, Φ]

/-- Above the buffer of the paper the value is positive. -/
lemma Ok.g_pos (h : f.Ok) {T : ℝ} (hT : f.Tstar < T) : 0 < f.g T := by
  have hμ := h.μh_pos; have hs := h.κs_pos; have hX := h.X_mul
  have hden : 0 < f.μh * (f.κ + f.s) := mul_pos hμ hs
  have eX : f.s / (f.μh * (f.κ + f.s)) = f.X / f.μh := by unfold X; field_simp
  by_cases h0 : f.θ = 0
  · have hT' : f.X / f.μh < T := by simpa [Tstar, h0, eX] using hT
    have hΦ : f.Φ T = T := by simp [Φ, h0]
    have : f.X < T * f.μh := (div_lt_iff₀ hμ).mp hT'
    simp only [g, hΦ, h0]; simp; linarith
  · have hT' : Real.log (1 + f.θ * (f.X / f.μh)) / f.θ < T := by
      have e : f.θ * f.s / (f.μh * (f.κ + f.s)) = f.θ * (f.X / f.μh) := by rw [← eX]; ring
      simpa [Tstar, h0, e] using hT
    have hbase : 0 < 1 + f.θ * (f.X / f.μh) := by
      have : 1 + f.θ * (f.X / f.μh) = (f.μh + f.θ * f.X) / f.μh := by field_simp
      rw [this]; exact div_pos h.slope_pos hμ
    have hE := Real.exp_pos (-f.θ * T)
    have hEE : Real.exp (-f.θ * T) * Real.exp (f.θ * T) = 1 := by rw [← Real.exp_add]; simp
    have hθg : f.θ * f.g T = Real.exp (-f.θ * T) * f.μh * (Real.exp (f.θ * T) - (1 + f.θ * (f.X / f.μh))) := by
      have e1 : f.θ * f.g T = f.μh * (f.θ * f.Φ T) - f.θ * (Real.exp (-f.θ * T) * f.X) := by unfold g; ring
      have e2 : f.μh * (f.X / f.μh) = f.X := by field_simp
      rw [e1, f.Φ_eq]
      calc _ = f.μh * 1 - f.μh * Real.exp (-f.θ * T) - f.θ * (Real.exp (-f.θ * T) * f.X) := by ring
        _ = f.μh * (Real.exp (-f.θ * T) * Real.exp (f.θ * T)) - f.μh * Real.exp (-f.θ * T)
              - f.θ * (Real.exp (-f.θ * T) * (f.μh * (f.X / f.μh))) := by rw [hEE, e2]
        _ = _ := by ring
    rcases lt_or_gt_of_ne h0 with hn | hp
    · have h1 : f.θ * T < Real.log (1 + f.θ * (f.X / f.μh)) := by
        have := (div_lt_iff_of_neg hn).mp hT'; linarith
      have h2 : Real.exp (f.θ * T) < 1 + f.θ * (f.X / f.μh) := by
        rw [← Real.exp_log hbase]; exact Real.exp_lt_exp.mpr h1
      have h3 : f.θ * f.g T < 0 := by
        rw [hθg]; exact mul_neg_of_pos_of_neg (mul_pos hE hμ) (by linarith)
      exact pos_of_mul_neg_right h3 hn.le
    · have h1 : Real.log (1 + f.θ * (f.X / f.μh)) < f.θ * T := by
        have := (div_lt_iff₀ hp).mp hT'; linarith
      have h2 : 1 + f.θ * (f.X / f.μh) < Real.exp (f.θ * T) := by
        conv_lhs => rw [← Real.exp_log hbase]
        exact Real.exp_lt_exp.mpr h1
      have h3 : 0 < f.θ * f.g T := by
        rw [hθg]; exact mul_pos (mul_pos hE hμ) (by linarith)
      exact (pos_iff_pos_of_mul_pos h3).mp hp
end Fund

/-! ### Paths of the fund and of a place in line -/

variable (f : Fund)

/-- Cash raised by sales per unit of assets under cash first: nothing while there is cash, the shortfall afterwards. -/
def sale (n c : ℝ → ℝ) (t : ℝ) : ℝ := if 0 < c t then 0 else max (f.k - n t) 0

/-- Equation (1) of the paper with the cap reduced by subscriptions at rate `n ≥ 0`, cash paid first.
`a` is the reported value of assets per share and `c` is cash per share. -/
structure Path (n a c : ℝ → ℝ) : Prop where
  n_nonneg : ∀ t, 0 ≤ t → 0 ≤ n t
  a_pos : ∀ t, 0 ≤ t → 0 < a t
  c_nonneg : ∀ t, 0 ≤ t → 0 ≤ c t
  a_cont : Continuous a
  c_cont : Continuous c
  a_deriv : ∀ t, 0 ≤ t → HasDerivWithinAt a ((f.κ - n t + f.μ - f.m) * a t - (1 + f.η) * (sale f n c t * a t)) (Ici t) t
  c_deriv : ∀ t, 0 ≤ t → HasDerivWithinAt c (-(f.k - n t) * a t + sale f n c t * a t) (Ici t) t

/-- A place in line. `S` is the probability of still being in line; the fill rate `h` is at least the cap,
because fills are pro rata. `V` is the expected money received so far. -/
structure Place (p h S V : ℝ → ℝ) : Prop where
  fill : ∀ t, 0 ≤ t → f.κ ≤ h t
  S_zero : S 0 = 1
  V_zero : V 0 = 0
  S_cont : Continuous S
  V_cont : Continuous V
  S_nonneg : ∀ t, 0 ≤ t → 0 ≤ S t
  S_deriv : ∀ t, 0 ≤ t → HasDerivWithinAt S (-(h t * S t)) (Ici t) t
  V_deriv : ∀ t, 0 ≤ t → HasDerivWithinAt V (p t * (h t * S t)) (Ici t) t

variable {f}

/-- Derivative of the price: `(μ̂ - η σ) a`. Subscriptions at reported value do not change it directly. -/
lemma price_deriv {n a c : ℝ → ℝ} (P : Path f n a c) {t : ℝ} (ht : 0 ≤ t) :
    HasDerivWithinAt (fun t => a t + c t) ((f.μh - f.η * sale f n c t) * a t) (Ici t) t := by
  have := (P.a_deriv t ht).add (P.c_deriv t ht)
  convert this using 1
  have hg := f.growth
  have : f.b = f.k + f.μh := rfl
  have e : f.κ - n t + f.μ - f.m = f.k + f.μh - n t := by linarith
  rw [e]; ring

/-- Discounted price change up to `t`, `∫₀ᵗ e^{-κ r} dp`, written after integration by parts. -/
def G (f : Fund) (p : ℝ → ℝ) (t : ℝ) : ℝ :=
  Real.exp (-f.κ * t) * p t - p 0 + f.κ * ∫ r in (0 : ℝ)..t, Real.exp (-f.κ * r) * p r

lemma G_cont {p : ℝ → ℝ} (hp : Continuous p) : Continuous (G f p) := by
  have hc : Continuous fun r : ℝ => Real.exp (-f.κ * r) * p r := by fun_prop
  have h1 : Continuous fun t : ℝ => ∫ r in (0 : ℝ)..t, Real.exp (-f.κ * r) * p r :=
    intervalIntegral.continuous_primitive (fun _ _ => hc.intervalIntegrable _ _) 0
  unfold G; fun_prop

lemma disc_deriv (t : ℝ) : HasDerivAt (fun t => Real.exp (-f.κ * t)) (-f.κ * Real.exp (-f.κ * t)) t := by
  have := ((hasDerivAt_id t).const_mul (-f.κ)).exp
  simp only [id, mul_one] at this
  convert this using 1; ring

lemma G_deriv {p : ℝ → ℝ} (hp : Continuous p) {p' t : ℝ} (h : HasDerivWithinAt p p' (Ici t) t) :
    HasDerivWithinAt (G f p) (Real.exp (-f.κ * t) * p') (Ici t) t := by
  have hc : Continuous fun r : ℝ => Real.exp (-f.κ * r) * p r := by fun_prop
  have h1 : HasDerivAt (fun t : ℝ => ∫ r in (0 : ℝ)..t, Real.exp (-f.κ * r) * p r) (Real.exp (-f.κ * t) * p t) t :=
    intervalIntegral.integral_hasDerivAt_right (hc.intervalIntegrable _ _) (hc.stronglyMeasurableAtFilter _ _) hc.continuousAt
  have h2 := (((disc_deriv (f := f) t).hasDerivWithinAt (s := Ici t)).mul h).sub_const (p 0)
  have h3 := h2.add ((h1.const_mul f.κ).hasDerivWithinAt (s := Ici t))
  exact h3.congr_deriv (by ring)

/-- The algebra of the proof, per unit of assets: `D = v'(y)`, `V = v(y) ≤ 0`, `σ` = sales. -/
lemma core (H : f.Ok) {n y V D σ : ℝ} (hn : 0 ≤ n) (hy : 0 ≤ y) (hD : 0 < D) (hV : V ≤ 0)
    (ode : (f.k + f.b * y) * D = f.μh - f.θ * V) (h0 : y = 0 → V = -f.X)
    (hσ : (σ = 0) ∨ (y = 0 ∧ σ = f.k - n ∧ 0 < f.k - n)) :
    0 ≤ (f.μh - f.η * σ) - f.κ * V + (f.b - n - (1 + f.η) * σ) * V + D * ((-(f.k - n) + σ) - y * (f.b - n - (1 + f.η) * σ)) := by
  rcases hσ with rfl | ⟨rfl, rfl, _⟩
  · have e : (f.μh - f.η * 0) - f.κ * V + (f.b - n - (1 + f.η) * 0) * V + D * ((-(f.k - n) + 0) - y * (f.b - n - (1 + f.η) * 0))
        = n * ((1 + y) * D - V) + (f.μh - f.θ * V - (f.k + f.b * y) * D) := by rw [f.θ_eq]; ring
    rw [e, ode]
    have : 0 ≤ (1 + y) * D - V := by nlinarith [mul_nonneg hy hD.le]
    simpa using mul_nonneg hn this
  · have hV0 := h0 rfl
    have e : (f.μh - f.η * (f.k - n)) - f.κ * V + (f.b - n - (1 + f.η) * (f.k - n)) * V
          + D * ((-(f.k - n) + (f.k - n)) - 0 * (f.b - n - (1 + f.η) * (f.k - n)))
        = f.η * n * (1 - f.X) + (f.X * (f.κ + f.s) - f.s) := by
      rw [hV0, f.s_eq]; unfold Fund.b; ring
    rw [e, H.X_mul]
    have : 0 ≤ f.η * n * (1 - f.X) := mul_nonneg (mul_nonneg f.η_pos.le hn) (by linarith [H.X_lt])
    linarith

/-- `G + e^{-κ t} a v(c / a)`. -/
def N (f : Fund) (a c : ℝ → ℝ) (t : ℝ) : ℝ :=
  G f (fun t => a t + c t) t + Real.exp (-f.κ * t) * (a t * f.v (c t / a t))

lemma ratio_nonneg {n a c : ℝ → ℝ} (P : Path f n a c) {t : ℝ} (ht : 0 ≤ t) : 0 ≤ c t / a t :=
  div_nonneg (P.c_nonneg t ht) (P.a_pos t ht).le

lemma v_path_cont (H : f.Ok) {n a c : ℝ → ℝ} (P : Path f n a c) : ContinuousOn (fun t => f.v (c t / a t)) (Ici 0) := by
  have hv : ContinuousOn f.v (Ici 0) := fun y hy => by
    obtain ⟨_, hd, _⟩ := H.v_deriv hy
    exact hd.continuousAt.continuousWithinAt
  have hy : ContinuousOn (fun t => c t / a t) (Ici 0) :=
    P.c_cont.continuousOn.div P.a_cont.continuousOn (fun t ht => (P.a_pos t ht).ne')
  exact hv.comp hy (fun t ht => ratio_nonneg P ht)

lemma N_cont (H : f.Ok) {n a c : ℝ → ℝ} (P : Path f n a c) : ContinuousOn (N f a c) (Ici 0) := by
  have h1 : ContinuousOn (G f (fun t => a t + c t)) (Ici 0) := (G_cont (P.a_cont.add P.c_cont)).continuousOn
  have h2 : ContinuousOn (fun t : ℝ => Real.exp (-f.κ * t)) (Ici 0) := by fun_prop
  exact h1.add (h2.mul (P.a_cont.continuousOn.mul (v_path_cont H P)))

/-- If the value of a place is not negative there is still cash, so nothing is sold. -/
lemma cash_of_value (H : f.Ok) {n a c : ℝ → ℝ} (P : Path f n a c) {t : ℝ} (ht : 0 ≤ t) (h : 0 ≤ f.v (c t / a t)) :
    sale f n c t = 0 := by
  have : 0 < c t := by
    rcases (P.c_nonneg t ht).lt_or_eq with h1 | h1
    · exact h1
    · rw [← h1, zero_div, Fund.v_zero] at h; linarith [H.X_pos]
  simp [sale, this]

/-- Heart of the proof: `min (N, G)` never falls, whatever the subscriptions are. -/
lemma M_mono (H : f.Ok) {n a c : ℝ → ℝ} (P : Path f n a c) {s t : ℝ} (hs : 0 ≤ s) (hst : s ≤ t) :
    min (N f a c s) (G f (fun t => a t + c t) s) ≤ min (N f a c t) (G f (fun t => a t + c t) t) := by
  set σ := sale f n c with hσ
  have hp : Continuous (fun t => a t + c t) := P.a_cont.add P.c_cont
  let α : ℝ → ℝ := fun t => (f.κ - n t + f.μ - f.m) * a t - (1 + f.η) * (σ t * a t)
  let γ : ℝ → ℝ := fun t => -(f.k - n t) * a t + σ t * a t
  have dG : ∀ t, 0 ≤ t → HasDerivWithinAt (G f (fun t => a t + c t)) (Real.exp (-f.κ * t) * ((f.μh - f.η * σ t) * a t)) (Ici t) t :=
    fun t ht => G_deriv hp (price_deriv P ht)
  have dN : ∀ t, 0 ≤ t → HasDerivWithinAt (N f a c) (Real.exp (-f.κ * t) * ((f.μh - f.η * σ t) * a t)
      + (-f.κ * Real.exp (-f.κ * t) * (a t * f.v (c t / a t)) + Real.exp (-f.κ * t) * (α t * f.v (c t / a t)
      + a t * (deriv f.v (c t / a t) * ((γ t * a t - c t * α t) / a t ^ 2))))) (Ici t) t := by
    intro t ht
    obtain ⟨v', hv, _, _⟩ := H.v_deriv (ratio_nonneg P ht)
    have hy := (P.c_deriv t ht).div (P.a_deriv t ht) (P.a_pos t ht).ne'
    have hvy := (hv.deriv ▸ hv).comp_hasDerivWithinAt t hy
    exact (dG t ht).add (((disc_deriv (f := f) t).hasDerivWithinAt).mul ((P.a_deriv t ht).mul hvy))
  refine min_mono (N_cont H P) (G_cont hp).continuousOn dN dG ?_ ?_ hs hst
  · intro t ht hle
    have ha := P.a_pos t ht
    have hE := Real.exp_pos (-f.κ * t)
    have hy := ratio_nonneg P ht
    obtain ⟨v', hv, hpos, hode⟩ := H.v_deriv hy
    have hV : f.v (c t / a t) ≤ 0 := by
      unfold N at hle
      have h1 : Real.exp (-f.κ * t) * (a t * f.v (c t / a t)) ≤ 0 := by linarith
      have h2 : a t * f.v (c t / a t) ≤ 0 := nonpos_of_mul_nonpos_right h1 hE
      exact nonpos_of_mul_nonpos_right h2 ha
    have hcase : σ t = 0 ∨ (c t / a t = 0 ∧ σ t = f.k - n t ∧ 0 < f.k - n t) := by
      rcases (P.c_nonneg t ht).lt_or_eq with h1 | h1
      · left; simp [hσ, sale, h1]
      · rcases le_or_gt (f.k - n t) 0 with h2 | h2
        · left; simp [hσ, sale, ← h1, h2]
        · right; exact ⟨by rw [← h1, zero_div], by simp [hσ, sale, ← h1, h2.le], h2⟩
    have hcore := core H (P.n_nonneg t ht) hy hpos hV hode (fun h => by rw [h, Fund.v_zero]) hcase
    have hg : f.κ - n t + f.μ - f.m = f.b - n t := by linarith [f.growth]
    have hc : c t = (c t / a t) * a t := (div_mul_cancel₀ _ ha.ne').symm
    have e : ((γ t * a t - c t * α t) / a t ^ 2) = (-(f.k - n t) + σ t) - (c t / a t) * (f.b - n t - (1 + f.η) * σ t) := by
      simp only [α, γ, hg]; field_simp
    rw [hv.deriv, e]
    simp only [α, hg]
    have := mul_nonneg (mul_nonneg hE.le ha.le) hcore
    convert this using 1; ring
  · intro t ht hle
    have ha := P.a_pos t ht
    have hE := Real.exp_pos (-f.κ * t)
    have hV : 0 ≤ f.v (c t / a t) := by
      unfold N at hle
      have h1 : 0 ≤ Real.exp (-f.κ * t) * (a t * f.v (c t / a t)) := by linarith
      exact nonneg_of_mul_nonneg_right (nonneg_of_mul_nonneg_right h1 hE) ha
    rw [hσ, cash_of_value H P ht hV]
    simp only [mul_zero, sub_zero]
    exact (mul_pos hE (mul_pos H.μh_pos ha)).le

/-- With a buffer above the critical one, `min (N, G)` is positive right after the start. -/
lemma M_pos (H : f.Ok) {n a c : ℝ → ℝ} (P : Path f n a c) (hbuf : f.Tstar < f.surv (c 0 / a 0)) :
    ∀ᶠ z in 𝓝[>] (0 : ℝ), 0 < min (N f a c z) (G f (fun t => a t + c t) z) := by
  have h0 : (0 : ℝ) ≤ 0 := le_refl _
  have hv0 : 0 < f.v (c 0 / a 0) := H.g_pos hbuf
  have hG0 : G f (fun t => a t + c t) 0 = 0 := by simp [G]
  have dG := G_deriv (f := f) (P.a_cont.add P.c_cont) (price_deriv P h0)
  rw [cash_of_value H P h0 hv0.le] at dG
  have hpos : 0 < Real.exp (-f.κ * 0) * ((f.μh - f.η * 0) * a 0) := by
    have := mul_pos H.μh_pos (P.a_pos 0 h0); simpa using this
  have h1 : Tendsto (slope (G f (fun t => a t + c t)) 0) (𝓝[>] 0)
      (𝓝 (Real.exp (-f.κ * 0) * ((f.μh - f.η * 0) * a 0))) := by
    have := dG.mono Ioi_subset_Ici_self
    rwa [hasDerivWithinAt_iff_tendsto_slope' (by simp)] at this
  have h2 : Tendsto (fun t => f.v (c t / a t)) (𝓝[>] 0) (𝓝 (f.v (c 0 / a 0))) :=
    (v_path_cont H P 0 (mem_Ici.mpr le_rfl)).mono_left (nhdsWithin_mono (0 : ℝ) Ioi_subset_Ici_self)
  filter_upwards [h1.eventually (lt_mem_nhds hpos), h2.eventually (lt_mem_nhds hv0), self_mem_nhdsWithin] with z hz hvz hz0
  have hz0' : (0 : ℝ) < z := hz0
  rw [slope_def_field, hG0, sub_zero, sub_zero, div_pos_iff_of_pos_right hz0'] at hz
  refine lt_min ?_ hz
  have := mul_pos (Real.exp_pos (-f.κ * z)) (mul_pos (P.a_pos z hz0'.le) hvz)
  unfold N; linarith

/-! ### The theorem -/

/-- **Theorem 2 (i), any horizon.** Above the buffer computed without subscriptions, for every non-negative path of
subscriptions and every line: an investor who stays in line until a date `t ≥ t₀` and is then paid the price gets, in
expectation, more than today's price, by a margin that does not shrink with `t`. -/
theorem no_run_horizon (H : f.Ok) {n a c h S V : ℝ → ℝ} (P : Path f n a c) (L : Place f (fun t => a t + c t) h S V)
    (hbuf : f.Tstar < f.surv (c 0 / a 0)) {t₀ : ℝ} (ht₀ : 0 < t₀) :
    ∃ ε > 0, ∀ t, t₀ ≤ t → a 0 + c 0 + ε ≤ V t + S t * (a t + c t) := by
  set p : ℝ → ℝ := fun t => a t + c t with hpdef
  have hp : Continuous p := P.a_cont.add P.c_cont
  -- a date before `t₀` at which the lower bound is already positive and the place is still held
  have hS : ∀ᶠ z in 𝓝[>] (0 : ℝ), 0 < S z := by
    have : Tendsto S (𝓝[>] 0) (𝓝 (S 0)) := (L.S_cont.tendsto 0).mono_left nhdsWithin_le_nhds
    exact this.eventually (lt_mem_nhds (by rw [L.S_zero]; exact one_pos))
  obtain ⟨z, hm, hSz, hz0, hzt⟩ := ((M_pos H P hbuf).and (hS.and (Ioo_mem_nhdsGT ht₀))).exists
  set m₀ := min (N f a c z) (G f p z) with hm₀
  have hGm : ∀ x, z ≤ x → m₀ ≤ G f p x := fun x hx => (M_mono H P hz0.le hx).trans (min_le_right _ _)
  have hG0 : ∀ x, 0 ≤ x → 0 ≤ G f p x := fun x hx => by
    have h1 := M_mono H P (le_refl 0) hx
    have h2 : G f p 0 = 0 := by simp [G]
    have h3 : 0 ≤ N f a c 0 := by
      have := mul_pos (P.a_pos 0 le_rfl) (H.g_pos hbuf)
      have e : N f a c 0 = a 0 * f.v (c 0 / a 0) := by
        unfold N; rw [show G f (fun t => a t + c t) 0 = 0 from h2]; simp
      rw [e]; exact this.le
    exact ((le_min h3 h2.ge).trans h1).trans (min_le_right _ _)
  let R : ℝ → ℝ := fun t => Real.exp (f.κ * t) * S t
  have hRc : Continuous R := by have := L.S_cont; fun_prop
  have hRn : ∀ t, 0 ≤ t → 0 ≤ R t := fun t ht => mul_nonneg (Real.exp_pos _).le (L.S_nonneg t ht)
  have dE : ∀ t, HasDerivAt (fun t => Real.exp (f.κ * t)) (f.κ * Real.exp (f.κ * t)) t := fun t => by
    have := ((hasDerivAt_id t).const_mul f.κ).exp
    simp only [id, mul_one] at this
    convert this using 1; ring
  have dR : ∀ t, 0 ≤ t → HasDerivWithinAt R (-(h t - f.κ) * R t) (Ici t) t := fun t ht => by
    have := (dE t).hasDerivWithinAt (s := Ici t) |>.mul (L.S_deriv t ht)
    convert this using 1; simp only [R]; ring
  -- `K_q = V + S p - p(0) - R (G - q)` does not fall while `q ≤ G`
  have hK : ∀ q s t : ℝ, 0 ≤ s → s ≤ t → (∀ x, s ≤ x → q ≤ G f p x) →
      V s + S s * p s - p 0 - R s * (G f p s - q) ≤ V t + S t * p t - p 0 - R t * (G f p t - q) := by
    intro q s t hs hst hq
    have hGc := G_cont (f := f) hp
    refine mono_right (F := fun t => V t + S t * p t - p 0 - R t * (G f p t - q))
      (F' := fun t => (h t - f.κ) * R t * (G f p t - q)) ?_ hst ?_ ?_
    · have := L.V_cont; have := L.S_cont; fun_prop
    · intro x hx
      have hx0 := hs.trans hx
      have d1 := price_deriv P hx0
      have d2 := ((L.V_deriv x hx0).add ((L.S_deriv x hx0).mul d1)).sub_const (p 0)
      have d3 := (dR x hx0).mul ((G_deriv (f := f) hp d1).sub_const q)
      have d4 := d2.sub d3
      convert d4 using 1
      have e : Real.exp (f.κ * x) * Real.exp (-f.κ * x) = 1 := by rw [← Real.exp_add]; simp
      have e2 : R x * (Real.exp (-f.κ * x) * ((f.μh - f.η * sale f n c x) * a x)) = S x * ((f.μh - f.η * sale f n c x) * a x) := by
        calc _ = (Real.exp (f.κ * x) * Real.exp (-f.κ * x)) * (S x * ((f.μh - f.η * sale f n c x) * a x)) := by simp only [R]; ring
          _ = _ := by rw [e, one_mul]
      rw [e2]; simp only [hpdef]; ring
    · intro x hx _
      have hx0 := hs.trans hx
      exact mul_nonneg (mul_nonneg (by linarith [L.fill x hx0]) (hRn x hx0)) (by linarith [hq x hx])
  have hRz : 0 < R z := mul_pos (Real.exp_pos _) hSz
  refine ⟨R z * m₀, mul_pos hRz hm, fun t ht => ?_⟩
  have hzt' : z ≤ t := hzt.le.trans ht
  have h1 := hK 0 0 z le_rfl hz0.le hG0
  have h2 := hK m₀ z t hz0.le hzt' hGm
  have h3 : G f p 0 = 0 := by simp [G]
  rw [L.S_zero, L.V_zero, h3] at h1
  have h4 : 0 ≤ R t * (G f p t - m₀) := mul_nonneg (hRn t (hz0.le.trans hzt')) (by linarith [hGm t hzt'])
  have h5 : p 0 = a 0 + c 0 := rfl
  have h6 : p t = a t + c t := rfl
  rw [← h5, ← h6]
  nlinarith

/-- **Theorem 2 (i).** If in addition `μ̂ < κ`, the value `W` of a place in a line that never ends exceeds the price. -/
theorem no_run (H : f.Ok) (hμκ : f.μh < f.κ) {n a c h S V : ℝ → ℝ} (P : Path f n a c)
    (L : Place f (fun t => a t + c t) h S V) (hbuf : f.Tstar < f.surv (c 0 / a 0)) {W : ℝ} (hW : Tendsto V atTop (𝓝 W)) :
    a 0 + c 0 < W := by
  obtain ⟨ε, hε, hb⟩ := no_run_horizon H P L hbuf one_pos
  have dE : ∀ q t : ℝ, HasDerivAt (fun t => Real.exp (q * t)) (q * Real.exp (q * t)) t := fun q t => by
    have := ((hasDerivAt_id t).const_mul q).exp
    simp only [id, mul_one] at this
    convert this using 1; ring
  -- the place survives at most like `e^{-κ t}`
  have hS : ∀ t, 0 ≤ t → Real.exp (f.κ * t) * S t ≤ 1 := fun t ht => by
    have := mono_right (F := fun t => -(Real.exp (f.κ * t) * S t)) (F' := fun t => (h t - f.κ) * (Real.exp (f.κ * t) * S t))
      (by have := L.S_cont; fun_prop) ht (fun x hx => by
        have := (((dE f.κ x).hasDerivWithinAt (s := Ici x)).mul (L.S_deriv x hx)).neg
        convert this using 1; ring)
      (fun x hx _ => mul_nonneg (by linarith [L.fill x hx]) (mul_nonneg (Real.exp_pos _).le (L.S_nonneg x hx)))
    simp only [mul_zero, Real.exp_zero, L.S_zero, one_mul] at this
    linarith
  -- the price grows at most like `e^{μ̂ t}`
  have hp : ∀ t, 0 ≤ t → Real.exp (-f.μh * t) * (a t + c t) ≤ a 0 + c 0 := fun t ht => by
    have := mono_right (F := fun t => -(Real.exp (-f.μh * t) * (a t + c t)))
      (F' := fun t => Real.exp (-f.μh * t) * (f.μh * c t + f.η * sale f n c t * a t))
      (by have := P.a_cont; have := P.c_cont; fun_prop) ht (fun x hx => by
        have := (((dE (-f.μh) x).hasDerivWithinAt (s := Ici x)).mul (price_deriv P hx)).neg
        convert this using 1; ring)
      (fun x hx _ => by
        have h1 : 0 ≤ sale f n c x := by unfold sale; split_ifs; exacts [le_rfl, le_max_right _ _]
        exact mul_nonneg (Real.exp_pos _).le (add_nonneg (mul_nonneg H.μh_pos.le (P.c_nonneg x hx))
          (mul_nonneg (mul_nonneg f.η_pos.le h1) (P.a_pos x hx).le)))
    simp only [mul_zero, Real.exp_zero, one_mul] at this
    linarith
  have hSp : ∀ t, 0 ≤ t → S t * (a t + c t) ≤ (a 0 + c 0) * Real.exp (-(f.κ - f.μh) * t) := fun t ht => by
    have h1 := hS t ht; have h2 := hp t ht
    have h3 : 0 ≤ Real.exp (-f.μh * t) * (a t + c t) :=
      mul_nonneg (Real.exp_pos _).le (add_nonneg (P.a_pos t ht).le (P.c_nonneg t ht))
    have h4 : (Real.exp (f.κ * t) * S t) * (Real.exp (-f.μh * t) * (a t + c t)) ≤ a 0 + c 0 :=
      (mul_le_of_le_one_left h3 h1).trans h2
    have e : Real.exp (-(f.κ - f.μh) * t) * (Real.exp (f.κ * t) * Real.exp (-f.μh * t)) = 1 := by
      rw [← Real.exp_add, ← Real.exp_add]; simp; ring
    calc S t * (a t + c t) = Real.exp (-(f.κ - f.μh) * t) * (Real.exp (f.κ * t) * Real.exp (-f.μh * t)) * (S t * (a t + c t)) := by rw [e, one_mul]
      _ = Real.exp (-(f.κ - f.μh) * t) * ((Real.exp (f.κ * t) * S t) * (Real.exp (-f.μh * t) * (a t + c t))) := by ring
      _ ≤ Real.exp (-(f.κ - f.μh) * t) * (a 0 + c 0) := mul_le_mul_of_nonneg_left h4 (Real.exp_pos _).le
      _ = _ := by ring
  have hlim : Tendsto (fun t => V t + (a 0 + c 0) * Real.exp (-(f.κ - f.μh) * t)) atTop (𝓝 (W + (a 0 + c 0) * 0)) := by
    refine hW.add (Tendsto.const_mul _ ?_)
    have : Tendsto (fun t : ℝ => -(f.κ - f.μh) * t) atTop atBot :=
      tendsto_id.const_mul_atTop_of_neg (by linarith)
    exact Real.tendsto_exp_atBot.comp this
  have : a 0 + c 0 + ε ≤ W + (a 0 + c 0) * 0 := by
    refine ge_of_tendsto hlim ?_
    filter_upwards [eventually_ge_atTop (1 : ℝ)] with t ht
    have h1 := hb t ht; have h2 := hSp t (by linarith)
    linarith
  linarith

/-! ### Two safeguards on the statement -/

/-- The condition of the theorem is the one of the paper: cash per unit of assets above `ω* / (1 - ω*) = (k / b) (e^{b T*} - 1)`. -/
theorem buffer_iff (H : f.Ok) {y : ℝ} (hy : 0 ≤ y) :
    f.Tstar < f.surv y ↔ f.k / f.b * (Real.exp (f.b * f.Tstar) - 1) < y := by
  have hk := H.k_pos; have hb := H.b_pos
  have hp : 0 < 1 + f.b * y / f.k := by positivity
  unfold Fund.surv
  rw [lt_div_iff₀ hb, Real.lt_log_iff_exp_lt hp, mul_comm f.Tstar f.b, div_mul_eq_mul_div, div_lt_iff₀ hb]
  constructor
  · intro h
    have h1 : Real.exp (f.b * f.Tstar) - 1 < f.b * y / f.k := by linarith
    have := (lt_div_iff₀ hk).mp h1
    linarith
  · intro h
    have h1 : Real.exp (f.b * f.Tstar) - 1 < f.b * y / f.k := (lt_div_iff₀ hk).mpr (by linarith)
    linarith

/-- The assumptions can be met together, so the theorem is not empty: subscriptions at rate `k` keep cash constant. -/
theorem assumptions_hold (H : f.Ok) : ∃ n a c h S V : ℝ → ℝ, Path f n a c ∧ Place f (fun t => a t + c t) h S V ∧
    f.Tstar < f.surv (c 0 / a 0) := by
  have hk := H.k_pos; have hb := H.b_pos
  set C : ℝ := max (f.k / f.b * (Real.exp (f.b * f.Tstar) - 1)) 0 + 1 with hC
  have hC0 : 0 < C := by have := le_max_right (f.k / f.b * (Real.exp (f.b * f.Tstar) - 1)) 0; linarith
  have dE : ∀ q t : ℝ, HasDerivAt (fun t => Real.exp (q * t)) (q * Real.exp (q * t)) t := fun q t => by
    have := ((hasDerivAt_id t).const_mul q).exp
    simp only [id, mul_one] at this
    convert this using 1; ring
  have hs : ∀ t, sale f (fun _ => f.k) (fun _ => C) t = 0 := fun t => by simp [sale, hC0]
  have hcont : Continuous fun r : ℝ => (Real.exp (f.μh * r) + C) * (f.κ * Real.exp (-f.κ * r)) := by fun_prop
  refine ⟨fun _ => f.k, fun t => Real.exp (f.μh * t), fun _ => C, fun _ => f.κ, fun t => Real.exp (-f.κ * t),
    fun t => ∫ r in (0 : ℝ)..t, (Real.exp (f.μh * r) + C) * (f.κ * Real.exp (-f.κ * r)), ?_, ?_, ?_⟩
  · refine ⟨fun _ _ => hk.le, fun _ _ => Real.exp_pos _, fun _ _ => hC0.le, by fun_prop, continuous_const, ?_, ?_⟩
    · intro t _
      rw [hs]
      have e : f.κ - f.k + f.μ - f.m = f.μh := by
        have h1 := f.growth; have h2 : f.b = f.k + f.μh := rfl; linarith
      have := (dE f.μh t).hasDerivWithinAt (s := Ici t)
      convert this using 1; rw [e]; ring
    · intro t _
      rw [hs]
      have := hasDerivWithinAt_const t (Ici t) C
      convert this using 1; ring
  · refine ⟨fun _ _ => le_rfl, by simp, by simp, by fun_prop,
      intervalIntegral.continuous_primitive (fun _ _ => hcont.intervalIntegrable _ _) 0, fun _ _ => (Real.exp_pos _).le, ?_, ?_⟩
    · intro t _
      have := (dE (-f.κ) t).hasDerivWithinAt (s := Ici t)
      convert this using 1; ring
    · intro t _
      exact (intervalIntegral.integral_hasDerivAt_right (hcont.intervalIntegrable _ _)
        (hcont.stronglyMeasurableAtFilter _ _) hcont.continuousAt).hasDerivWithinAt
  · have e : C / Real.exp (f.μh * 0) = C := by simp
    show f.Tstar < f.surv (C / Real.exp (f.μh * 0))
    rw [e, buffer_iff H hC0.le]
    have := le_max_left (f.k / f.b * (Real.exp (f.b * f.Tstar) - 1)) 0
    linarith

end Newcomers

#print axioms Newcomers.no_run
#print axioms Newcomers.buffer_iff
#print axioms Newcomers.assumptions_hold
