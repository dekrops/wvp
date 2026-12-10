import WCL2K2.Lemmas

/-!
What is proved about `kleene-2` in RFC 0008's full model:

* `decides_as_kleene_1`: every requirement `kleene-1` decides, `kleene-2` decides the same way, so
  the semantics only turns some `unknown`s into `TRUE` or `FALSE`;
* `eval_monotone`, `definite_decision_is_stable`: RFC 0008's stability, for `kleene-2`, along a
  settled extension whose records conform to their fields' `minimum`.
-/

namespace WCL2K2

open Verified.Contract
open WCL2 (Aggregate Judged number selected uniq definite sumOf Settled)

/-- A `TRUE` or `FALSE`, once there, is kept. -/
def KeptTruth (a b : Truth) : Prop := (a = .true → b = .true) ∧ (a = .false → b = .false)

/-! ## Equations -/

/-- An existential's value from its bodies' values. -/
def exVal (closed : Bool) (values : List Truth) : Truth :=
  if Truth.any values = .false ∧ closed = false then .unknown else Truth.any values

/-- A universal's value from its bodies' values. -/
def allVal (closed : Bool) (values : List Truth) : Truth :=
  if Truth.all values = .true ∧ closed = false then .unknown else Truth.all values

theorem eval_cmp (minimums : Minimums) (env : Env) (op : Op) (left right : WCL2.Term) (scope : Scope) :
    eval minimums env (.cmp op left right) scope = (WCL2.Pred.cmp op left right).eval env scope := by
  simp only [eval]

theorem eval_ex (minimums : Minimums) (env : Env) (var kind : String) (body : WCL2.Pred) (scope : Scope) :
    eval minimums env (.ex var kind body) scope =
      exVal (env.closed kind) ((env.records kind).map fun record => eval minimums env body ((var, record) :: scope)) := by
  simp only [eval, exVal]

theorem eval_all (minimums : Minimums) (env : Env) (var kind : String) (body : WCL2.Pred) (scope : Scope) :
    eval minimums env (.all var kind body) scope =
      allVal (env.closed kind) ((env.records kind).map fun record => eval minimums env body ((var, record) :: scope)) := by
  simp only [eval, allVal]

theorem l1_ex (env : Env) (var kind : String) (body : WCL2.Pred) (scope : Scope) :
    (WCL2.Pred.ex var kind body).eval env scope =
      exVal (env.closed kind) ((env.records kind).map fun record => body.eval env ((var, record) :: scope)) := by
  simp only [WCL2.Pred.eval, exVal]

theorem l1_all (env : Env) (var kind : String) (body : WCL2.Pred) (scope : Scope) :
    (WCL2.Pred.all var kind body).eval env scope =
      allVal (env.closed kind) ((env.records kind).map fun record => body.eval env ((var, record) :: scope)) := by
  simp only [WCL2.Pred.eval, allVal]

theorem exVal_kept {earlier later : Env} (ext : Extends earlier later) (kind : String)
    (f g : Record → Truth) (keep : ∀ record, KeptTruth (f record) (g record)) :
    KeptTruth (exVal (earlier.closed kind) ((earlier.records kind).map f))
      (exVal (later.closed kind) ((later.records kind).map g)) := by
  constructor
  · intro h
    unfold exVal at h ⊢
    split at h
    · contradiction
    · obtain ⟨record, member, value⟩ := List.mem_map.mp (any_eq_true.mp h)
      have seen : Truth.any ((later.records kind).map g) = .true :=
        any_eq_true.mpr (List.mem_map.mpr ⟨record, ext.records kind record member, (keep record).1 value⟩)
      split
      · rename_i guard
        rw [seen] at guard
        exact absurd guard.1 (by decide)
      · exact seen
  · intro h
    unfold exVal at h ⊢
    split at h
    · contradiction
    · rename_i guard
      have allFalse := any_eq_false.mp h
      have closed : earlier.closed kind = true := by
        cases c : earlier.closed kind with
        | true => rfl
        | false => exact absurd ⟨h, c⟩ guard
      obtain ⟨stillClosed, nothingNew⟩ := ext.closed kind closed
      have seen : Truth.any ((later.records kind).map g) = .false := by
        apply any_eq_false.mpr
        intro value member
        obtain ⟨record, inLater, rfl⟩ := List.mem_map.mp member
        exact (keep record).2 (allFalse _ (List.mem_map.mpr ⟨record, nothingNew record inLater, rfl⟩))
      split
      · rename_i guard'
        rw [stillClosed] at guard'
        exact absurd guard'.2 (by decide)
      · exact seen

theorem allVal_kept {earlier later : Env} (ext : Extends earlier later) (kind : String)
    (f g : Record → Truth) (keep : ∀ record, KeptTruth (f record) (g record)) :
    KeptTruth (allVal (earlier.closed kind) ((earlier.records kind).map f))
      (allVal (later.closed kind) ((later.records kind).map g)) := by
  constructor
  · intro h
    unfold allVal at h ⊢
    split at h
    · contradiction
    · rename_i guard
      have allTrue := all_eq_true.mp h
      have closed : earlier.closed kind = true := by
        cases c : earlier.closed kind with
        | true => rfl
        | false => exact absurd ⟨h, c⟩ guard
      obtain ⟨stillClosed, nothingNew⟩ := ext.closed kind closed
      have seen : Truth.all ((later.records kind).map g) = .true := by
        apply all_eq_true.mpr
        intro value member
        obtain ⟨record, inLater, rfl⟩ := List.mem_map.mp member
        exact (keep record).1 (allTrue _ (List.mem_map.mpr ⟨record, nothingNew record inLater, rfl⟩))
      split
      · rename_i guard'
        rw [stillClosed] at guard'
        exact absurd guard'.2 (by decide)
      · exact seen
  · intro h
    unfold allVal at h ⊢
    split at h
    · contradiction
    · obtain ⟨record, member, value⟩ := List.mem_map.mp (all_eq_false.mp h)
      have seen : Truth.all ((later.records kind).map g) = .false :=
        all_eq_false.mpr (List.mem_map.mpr ⟨record, ext.records kind record member, (keep record).2 value⟩)
      split
      · rename_i guard
        rw [seen] at guard
        exact absurd guard.1 (by decide)
      · exact seen

theorem and_kept {a b a' b' : Truth} (l : KeptTruth a a') (r : KeptTruth b b') :
    KeptTruth (a.and b) (a'.and b') := by
  constructor
  · intro h
    have ⟨hl, hr⟩ := and_eq_true.mp h
    exact and_eq_true.mpr ⟨l.1 hl, r.1 hr⟩
  · intro h
    rcases and_eq_false.mp h with hl | hr
    · exact and_eq_false.mpr (Or.inl (l.2 hl))
    · exact and_eq_false.mpr (Or.inr (r.2 hr))

theorem or_kept {a b a' b' : Truth} (l : KeptTruth a a') (r : KeptTruth b b') :
    KeptTruth (a.or b) (a'.or b') := by
  constructor
  · intro h
    rcases or_eq_true.mp h with hl | hr
    · exact or_eq_true.mpr (Or.inl (l.1 hl))
    · exact or_eq_true.mpr (Or.inr (r.1 hr))
  · intro h
    have ⟨hl, hr⟩ := or_eq_false.mp h
    exact or_eq_false.mpr ⟨l.2 hl, r.2 hr⟩

theorem not_kept {a a' : Truth} (k : KeptTruth a a') : KeptTruth a.not a'.not :=
  ⟨fun h => not_eq_true.mpr (k.2 (not_eq_true.mp h)), fun h => not_eq_false.mpr (k.1 (not_eq_false.mp h))⟩

/-! ## The bounds, record by record -/

theorem lo_total (fn : Aggregate) (records : List Record) (f : Record → Truth) :
    ((records.map fun record => (record, f record)).map fun pair => loPart pair.2 (amount fn pair.1)) =
      records.map fun record => loPart (f record) (amount fn record) := by
  simp [List.map_map, Function.comp_def]

theorem hi_total (fn : Aggregate) (records : List Record) (f : Record → Truth) :
    ((records.map fun record => (record, f record)).map fun pair => hiPart pair.2 (amount fn pair.1)) =
      records.map fun record => hiPart (f record) (amount fn record) := by
  simp [List.map_map, Function.comp_def]

theorem mem_trueValues (field : String) (records : List Record) (f : Record → Truth) (x : Option Value) :
    x ∈ trueValues field (records.map fun record => (record, f record)) ↔
      ∃ record ∈ records, f record = .true ∧ record.get field = x := by
  simp only [trueValues, selected, List.map_map, List.mem_map, List.mem_filter, Function.comp_def,
    decide_eq_true_eq]
  constructor
  · rintro ⟨⟨r, b⟩, ⟨⟨r', m, he⟩, hb⟩, hx⟩
    simp only [Prod.mk.injEq] at he
    obtain ⟨rfl, rfl⟩ := he
    exact ⟨r', m, hb, hx⟩
  · rintro ⟨r, m, hb, hx⟩
    exact ⟨(r, f r), ⟨⟨r, m, rfl⟩, hb⟩, hx⟩

theorem mem_possibleValues (field : String) (records : List Record) (f : Record → Truth) (x : Option Value) :
    x ∈ possibleValues field (records.map fun record => (record, f record)) ↔
      ∃ record ∈ records, f record ≠ .false ∧ record.get field = x := by
  simp only [possibleValues, List.map_map, List.mem_map, List.mem_filter, Function.comp_def,
    decide_eq_true_eq]
  constructor
  · rintro ⟨⟨r, b⟩, ⟨⟨r', m, he⟩, hb⟩, hx⟩
    simp only [Prod.mk.injEq] at he
    obtain ⟨rfl, rfl⟩ := he
    exact ⟨r', m, hb, hx⟩
  · rintro ⟨r, m, hb, hx⟩
    exact ⟨(r, f r), ⟨⟨r, m, rfl⟩, hb⟩, hx⟩

/-- The interval is never empty. -/
theorem bounds_nonempty (minimums : Minimums) (kind : String) (closed : Bool) (fn : Aggregate)
    (records : List Record) (f : Record → Truth) :
    Nonempty (lower minimums kind closed fn (records.map fun record => (record, f record)))
      (upper closed fn (records.map fun record => (record, f record))) := by
  intro a b ha hb
  unfold upper at hb
  split at hb
  · cases fn with
    | countDistinct field =>
      simp only [lower, Option.some.injEq] at ha hb
      subst ha hb
      apply Int.ofNat_le.mpr
      apply uniq_length_le
      intro x m
      obtain ⟨r, mr, hr, hx⟩ := (mem_trueValues field records f x).mp m
      exact (mem_possibleValues field records f x).mpr ⟨r, mr, by rw [hr]; decide, hx⟩
    | count | sum =>
      simp only [lower, Option.some.injEq] at ha hb
      split at ha
      · simp only [Option.some.injEq] at ha
        subst ha hb
        rw [lo_total, hi_total]
        exact total_map_le _ _ _ fun r _ => loPart_le_hiPart _ _
      · contradiction
  · contradiction

/-! ## Agreement with `kleene-1` -/

theorem parts_definite (judged : Judged) (settled : ∀ pair ∈ judged, pair.2 ≠ .unknown) (a : Record → Int) :
    total (judged.map fun pair => loPart pair.2 (a pair.1)) = total ((selected judged).map a) ∧
      total (judged.map fun pair => hiPart pair.2 (a pair.1)) = total ((selected judged).map a) := by
  induction judged with
  | nil => simp [selected, total]
  | cons pair rest ih =>
    obtain ⟨r, b⟩ := pair
    have hb : b ≠ .unknown := settled (r, b) (by simp)
    have ⟨hl, hh⟩ := ih fun p m => settled p (by simp [m])
    cases b with
    | unknown => contradiction
    | true =>
      simp only [selected, List.map_cons, List.filter_cons, decide_true, if_true, total, loPart, hiPart] at hl hh ⊢
      exact ⟨by rw [hl], by rw [hh]⟩
    | false =>
      simp only [selected, List.map_cons, List.filter_cons, total, loPart, hiPart] at hl hh ⊢
      simp only [reduceCtorEq, decide_false, Bool.false_eq_true, if_false]
      exact ⟨by rw [hl]; omega, by rw [hh]; omega⟩

theorem total_ones (l : List Record) : total (l.map fun _ => (1 : Int)) = l.length := by
  induction l with
  | nil => simp [total]
  | cons x rest ih => simp only [List.map_cons, total, ih, List.length_cons]; omega

theorem total_of_sumOf (field : String) (l : List Record) (n : Int)
    (h : sumOf (l.map fun record => number (record.get field)) = some n) :
    total (l.map fun record => (number (record.get field)).getD 0) = n := by
  induction l generalizing n with
  | nil => simp_all [sumOf, total]
  | cons x rest ih =>
    simp only [List.map_cons] at h ⊢
    cases hx : number (x.get field) with
    | none => simp [sumOf, hx] at h
    | some a =>
      simp only [sumOf, hx] at h
      cases hr : sumOf (rest.map fun record => number (record.get field)) with
      | none => simp [hr] at h
      | some m =>
        simp only [hr, Option.map_some, Option.some.injEq] at h
        simp only [total, Option.getD_some, ih m hr]
        omega

/-- Where RFC 0008's aggregate has a value, the interval is that single value. -/
theorem bounds_of_value (minimums : Minimums) (kind : String) (closed : Bool) (fn : Aggregate)
    (judged : Judged) (n : Int) (h : fn.value closed judged = some n) :
    lower minimums kind closed fn judged = some n ∧ upper closed fn judged = some n := by
  obtain ⟨hc, hd⟩ := WCL2.aggregate_value_requires_closed fn closed judged n h
  have settled : ∀ pair ∈ judged, pair.2 ≠ .unknown := fun pair m => by
    have := List.all_eq_true.mp hd pair m
    simpa using this
  unfold Aggregate.value at h
  simp only [hc, hd, and_self, if_true] at h
  cases fn with
  | count =>
    have ⟨hl, hh⟩ := parts_definite judged settled (amount .count)
    have e : amount .count = fun _ => (1 : Int) := by funext r; rfl
    simp only [Option.some.injEq] at h
    simp only [lower, upper, hc, true_or, if_true]
    rw [hl, hh, e, total_ones, h]
    exact ⟨rfl, rfl⟩
  | sum field =>
    have ⟨hl, hh⟩ := parts_definite judged settled (amount (.sum field))
    have hn := total_of_sumOf field (selected judged) n h
    have e : amount (.sum field) = fun r => (number (r.get field)).getD 0 := by funext r; rfl
    simp only [lower, upper, hc, true_or, if_true]
    rw [hl, hh, e, hn]
    exact ⟨rfl, rfl⟩
  | countDistinct field =>
    have same : possibleValues field judged = trueValues field judged := by
      unfold possibleValues trueValues selected
      congr 2
      apply List.filter_congr
      intro pair m
      have := settled pair m
      cases hp : pair.2 <;> simp_all
    simp only [Option.some.injEq] at h
    simp only [lower, upper, hc, if_true, same, trueValues, h, and_self]

/-- Every requirement `kleene-1` decides, `kleene-2` decides the same way. -/
theorem decides_as_kleene_1 (minimums : Minimums) (env : Env) (pred : WCL2.Pred) :
    ∀ scope, KeptTruth (pred.eval env scope) (eval minimums env pred scope) := by
  have refl : Extends env env := ⟨rfl, rfl, fun _ _ m => m, fun _ c => ⟨c, fun _ m => m⟩⟩
  induction pred with
  | cmp op left right => intro scope; rw [eval_cmp]; exact ⟨id, id⟩
  | and left right ihl ihr =>
    intro scope; simp only [eval, WCL2.Pred.eval]; exact and_kept (ihl scope) (ihr scope)
  | or left right ihl ihr =>
    intro scope; simp only [eval, WCL2.Pred.eval]; exact or_kept (ihl scope) (ihr scope)
  | not arg ih =>
    intro scope; simp only [eval, WCL2.Pred.eval]; exact not_kept (ih scope)
  | ex var kind body ih =>
    intro scope; rw [eval_ex, l1_ex]
    exact exVal_kept refl kind _ _ fun record => ih ((var, record) :: scope)
  | all var kind body ih =>
    intro scope; rw [eval_all, l1_all]
    exact allVal_kept refl kind _ _ fun record => ih ((var, record) :: scope)
  | agg fn var kind body op bound ih =>
    intro scope
    have same : ∀ v : Truth, v ≠ .unknown →
        (WCL2.Pred.agg fn var kind body op bound).eval env scope = v →
        eval minimums env (.agg fn var kind body op bound) scope = v := by
      intro v hv h
      simp only [WCL2.Pred.eval] at h
      split at h
      · rename_i n b hval hb
        obtain ⟨_, hd⟩ := WCL2.aggregate_value_requires_closed fn _ _ n hval
        have bodies : ((env.records kind).map fun record =>
            (record, eval minimums env body ((var, record) :: scope))) =
            (env.records kind).map fun record => (record, body.eval env ((var, record) :: scope)) := by
          apply List.map_congr_left
          intro record m
          have settled := List.all_eq_true.mp hd (record, body.eval env ((var, record) :: scope))
            (List.mem_map.mpr ⟨record, m, rfl⟩)
          simp only [ne_eq, decide_eq_true_eq] at settled
          have k := ih ((var, record) :: scope)
          cases hr : body.eval env ((var, record) :: scope) with
          | true => rw [k.1 hr]
          | false => rw [k.2 hr]
          | unknown => exact absurd hr settled
        have ⟨hl, hu⟩ := bounds_of_value minimums kind (env.closed kind) fn _ n hval
        simp only [eval, aggVal, hb]
        rw [bodies, hl, hu]
        cases b with
        | num x => simp only [number]; rw [cmpI_point]; exact h
        | text _ => cases op <;> simp [Verified.Contract.compare] at h <;> exact absurd h.symm hv
        | bool _ => cases op <;> simp [Verified.Contract.compare] at h <;> exact absurd h.symm hv
      · exact absurd h.symm hv
    exact ⟨same .true (by decide), same .false (by decide)⟩

/-! ## Stability -/

/-- A settled extension whose records conform to their fields' declared `minimum` (step 3). -/
structure Settled2 (minimums : Minimums) (earlier later : Env) : Prop where
  settled : Settled earlier later
  conform : ∀ kind field k, minimums kind field = some k →
    ∀ record ∈ later.records kind, ∃ n, number (record.get field) = some n ∧ k ≤ n

theorem linear_lower_kept {earlier later : Env} (settled : Settled earlier later) (kind : String)
    (a : Record → Int) (bounded : Bool)
    (unseen : bounded = true → ∀ record ∈ later.records kind, 0 ≤ a record)
    (f g : Record → Truth) (keep : ∀ record, KeptTruth (f record) (g record)) :
    LoLe (if earlier.closed kind = true ∨ bounded = true then
            some (total ((earlier.records kind).map fun record => loPart (f record) (a record))) else none)
      (if later.closed kind = true ∨ bounded = true then
            some (total ((later.records kind).map fun record => loPart (g record) (a record))) else none) := by
  have ext := settled.ext
  have pointwise : total ((earlier.records kind).map fun record => loPart (f record) (a record)) ≤
      total ((earlier.records kind).map fun record => loPart (g record) (a record)) :=
    total_map_le _ _ _ fun record _ => loPart_kept _ _ _ (keep record)
  by_cases hc : earlier.closed kind = true
  · have stillClosed := (ext.closed kind hc).1
    have reordered := WCL2.closed_listing_is_reordered settled kind hc
    simp only [hc, stillClosed, true_or, if_true, LoLe]
    rw [total_perm (reordered.map _)]
    exact pointwise
  · by_cases hb : bounded = true
    · simp only [hb, or_true, if_true, LoLe]
      rw [total_of_grown (settled.earlierDistinct kind) (settled.laterDistinct kind) (ext.records kind)]
      have extra := total_nonneg ((later.records kind).filter fun r => !decide (r ∈ earlier.records kind))
        (fun record => loPart (g record) (a record)) fun record m =>
          loPart_nonneg _ _ (unseen hb record (List.mem_filter.mp m).1)
      omega
    · have hc' : earlier.closed kind = false := by simpa using hc
      have hb' : bounded = false := by simpa using hb
      simp only [hc', hb', Bool.false_eq_true, or_self, if_false, LoLe]

theorem lower_kept {minimums : Minimums} {earlier later : Env} (s : Settled2 minimums earlier later)
    (kind : String) (fn : Aggregate) (f g : Record → Truth) (keep : ∀ record, KeptTruth (f record) (g record)) :
    LoLe (lower minimums kind (earlier.closed kind) fn ((earlier.records kind).map fun record => (record, f record)))
      (lower minimums kind (later.closed kind) fn ((later.records kind).map fun record => (record, g record))) := by
  cases fn with
  | countDistinct field =>
    simp only [lower, LoLe]
    apply Int.ofNat_le.mpr
    apply uniq_length_le
    intro x m
    obtain ⟨r, mr, hr, hx⟩ := (mem_trueValues field _ f x).mp m
    exact (mem_trueValues field _ g x).mpr ⟨r, s.settled.ext.records kind r mr, (keep r).1 hr, hx⟩
  | count =>
    simp only [lower, lo_total]
    exact linear_lower_kept s.settled kind (amount .count) _ (fun _ r _ => by simp [amount]) f g keep
  | sum field =>
    simp only [lower, lo_total]
    apply linear_lower_kept s.settled kind (amount (.sum field)) _ _ f g keep
    intro hb record m
    simp only [boundsOpen] at hb
    split at hb
    · rename_i k hk
      obtain ⟨n, hn, hkn⟩ := s.conform kind field k hk record m
      have : 0 ≤ k := by simpa using hb
      simp only [amount, hn, Option.getD_some]
      omega
    · contradiction

theorem upper_kept {minimums : Minimums} {earlier later : Env} (s : Settled2 minimums earlier later)
    (kind : String) (fn : Aggregate) (f g : Record → Truth) (keep : ∀ record, KeptTruth (f record) (g record)) :
    HiLe (upper (later.closed kind) fn ((later.records kind).map fun record => (record, g record)))
      (upper (earlier.closed kind) fn ((earlier.records kind).map fun record => (record, f record))) := by
  have ext := s.settled.ext
  by_cases hc : earlier.closed kind = true
  · obtain ⟨stillClosed, nothingNew⟩ := ext.closed kind hc
    have reordered := WCL2.closed_listing_is_reordered s.settled kind hc
    cases fn with
    | countDistinct field =>
      simp only [upper, hc, stillClosed, if_true, HiLe]
      apply Int.ofNat_le.mpr
      apply uniq_length_le
      intro x m
      obtain ⟨r, mr, hr, hx⟩ := (mem_possibleValues field _ g x).mp m
      refine (mem_possibleValues field _ f x).mpr ⟨r, nothingNew r mr, fun hf => hr ((keep r).2 hf), hx⟩
    | count | sum =>
      simp only [upper, hc, stillClosed, if_true, HiLe, hi_total]
      rw [total_perm (reordered.map _)]
      exact total_map_le _ _ _ fun record _ => hiPart_kept _ _ _ (keep record)
  · have hc' : earlier.closed kind = false := by simpa using hc
    have hn : upper (earlier.closed kind) fn
        ((earlier.records kind).map fun record => (record, f record)) = none := by
      simp [upper, hc']
    rw [hn]
    cases upper (later.closed kind) fn ((later.records kind).map fun record => (record, g record)) <;>
      simp [HiLe]

theorem aggVal_kept {minimums : Minimums} {earlier later : Env} (s : Settled2 minimums earlier later)
    (fn : Aggregate) (kind : String) (op : Op) (f g : Record → Truth)
    (keep : ∀ record, KeptTruth (f record) (g record)) (bound : Option Value) :
    KeptTruth (aggVal minimums earlier fn kind op f bound) (aggVal minimums later fn kind op g bound) := by
  unfold aggVal
  cases number bound with
  | none => exact ⟨id, id⟩
  | some x =>
    exact cmpI_kept op x (lower_kept s kind fn f g keep) (upper_kept s kind fn f g keep)
      (bounds_nonempty minimums kind (later.closed kind) fn (later.records kind) g)

/-- Monotonicity along a settled extension, for `kleene-2`: a requirement that is true stays true
    and one that is false stays false. Only `unknown` can change. -/
theorem eval_monotone {minimums : Minimums} {earlier later : Env} (s : Settled2 minimums earlier later)
    (pred : WCL2.Pred) : ∀ scope, KeptTruth (eval minimums earlier pred scope) (eval minimums later pred scope) := by
  induction pred with
  | cmp op left right =>
    intro scope
    rw [eval_cmp, eval_cmp]
    exact WCL2.eval_monotone s.settled (.cmp op left right) scope
  | and left right ihl ihr => intro scope; simp only [eval]; exact and_kept (ihl scope) (ihr scope)
  | or left right ihl ihr => intro scope; simp only [eval]; exact or_kept (ihl scope) (ihr scope)
  | not arg ih => intro scope; simp only [eval]; exact not_kept (ih scope)
  | ex var kind body ih =>
    intro scope; rw [eval_ex, eval_ex]
    exact exVal_kept s.settled.ext kind _ _ fun record => ih ((var, record) :: scope)
  | all var kind body ih =>
    intro scope; rw [eval_all, eval_all]
    exact allVal_kept s.settled.ext kind _ _ fun record => ih ((var, record) :: scope)
  | agg fn var kind body op bound ih =>
    intro scope
    simp only [eval]
    rw [WCL2.term_eval_extends s.settled.ext scope bound]
    exact aggVal_kept s fn kind op _ _ (fun record => ih ((var, record) :: scope)) _

/-- Between an environment and a settled, conforming extension of it, a supported decision stays
    supported and a contradicted one stays contradicted, under `kleene-2`. -/
theorem definite_decision_is_stable {minimums : Minimums} {earlier later : Env}
    (s : Settled2 minimums earlier later) (requirements : List WCL2.Pred) :
    (evaluate minimums earlier requirements = .supported → evaluate minimums later requirements = .supported) ∧
      (evaluate minimums earlier requirements = .contradicted →
        evaluate minimums later requirements = .contradicted) := by
  unfold evaluate
  constructor
  · intro h
    apply (supported_iff_all_true _).mpr
    intro value member
    obtain ⟨requirement, inRequirements, rfl⟩ := List.mem_map.mp member
    exact (eval_monotone s requirement []).1
      ((supported_iff_all_true _).mp h _ (List.mem_map.mpr ⟨requirement, inRequirements, rfl⟩))
  · intro h
    apply (contradicted_iff_some_false _).mpr
    obtain ⟨requirement, inRequirements, value⟩ :=
      List.mem_map.mp ((contradicted_iff_some_false _).mp h)
    exact List.mem_map.mpr ⟨requirement, inRequirements, (eval_monotone s requirement []).2 value⟩

end WCL2K2
