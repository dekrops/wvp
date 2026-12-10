import WCL2K2.Semantics
import WCL2.Theorems

/-! Lemmas about totals, distinct values and interval comparisons. -/

namespace WCL2K2

open Verified.Contract
open WCL2 (Aggregate Judged number selected uniq)

/-! ## Totals -/

theorem total_append (a b : List Int) : total (a ++ b) = total a + total b := by
  induction a with
  | nil => simp [total]
  | cons x rest ih => simp only [List.cons_append, total, ih]; omega

theorem total_perm {a b : List Int} (h : a.Perm b) : total a = total b := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp only [total, ih]
  | swap x y rest => simp only [total]; omega
  | trans _ _ ih₁ ih₂ => exact ih₁.trans ih₂

theorem total_map_le {α : Type} (l : List α) (f g : α → Int) (h : ∀ a ∈ l, f a ≤ g a) :
    total (l.map f) ≤ total (l.map g) := by
  induction l with
  | nil => simp [total]
  | cons x rest ih =>
    simp only [List.map_cons, total]
    have hx := h x (by simp)
    have hr := ih (fun a m => h a (by simp [m]))
    omega

theorem total_nonneg {α : Type} (l : List α) (f : α → Int) (h : ∀ a ∈ l, 0 ≤ f a) :
    0 ≤ total (l.map f) := by
  induction l with
  | nil => simp [total]
  | cons x rest ih =>
    simp only [List.map_cons, total]
    have hx := h x (by simp)
    have hr := ih (fun a m => h a (by simp [m]))
    omega

/-! ## Lists listed once -/

theorem perm_of_mem_iff {α : Type} [DecidableEq α] {a b : List α} (ha : a.Nodup) (hb : b.Nodup)
    (h : ∀ x, x ∈ a ↔ x ∈ b) : a.Perm b := by
  apply List.perm_iff_count.mpr
  intro x
  rw [List.Nodup.count ha, List.Nodup.count hb]
  simp only [h]

theorem nodup_filter {α : Type} {l : List α} (p : α → Bool) (h : l.Nodup) : (l.filter p).Nodup :=
  List.Nodup.sublist List.filter_sublist h

/-- A list listed once, inside another, is no longer than it. -/
theorem length_le_of_subset {α : Type} [DecidableEq α] {a b : List α} (ha : a.Nodup) (hb : b.Nodup)
    (h : ∀ x ∈ a, x ∈ b) : a.length ≤ b.length := by
  have kept : (b.filter fun x => decide (x ∈ a)).Perm a :=
    perm_of_mem_iff (nodup_filter _ hb) ha fun x => by
      simp only [List.mem_filter, decide_eq_true_eq]
      exact ⟨fun m => m.2, fun m => ⟨h x m, m⟩⟩
  rw [← kept.length_eq]
  exact List.filter_sublist.length_le

theorem uniq_length_le {α : Type} [DecidableEq α] {xs ys : List α} (h : ∀ x ∈ xs, x ∈ ys) :
    (uniq xs).length ≤ (uniq ys).length :=
  length_le_of_subset (WCL2.nodup_uniq xs) (WCL2.nodup_uniq ys) fun x m =>
    (WCL2.mem_uniq x ys).mpr (h x ((WCL2.mem_uniq x xs).mp m))

/-- A listing that only gained records is the earlier one, reordered, followed by the new ones. -/
theorem total_of_grown {earlier later : List Record} (he : earlier.Nodup) (hl : later.Nodup)
    (grown : ∀ r ∈ earlier, r ∈ later) (f : Record → Int) :
    total (later.map f) =
      total (earlier.map f) + total ((later.filter fun r => !decide (r ∈ earlier)).map f) := by
  have split := List.filter_append_perm (fun r => decide (r ∈ earlier)) later
  have old : (later.filter fun r => decide (r ∈ earlier)).Perm earlier :=
    perm_of_mem_iff (nodup_filter _ hl) he fun x => by
      simp only [List.mem_filter, decide_eq_true_eq]
      exact ⟨fun m => m.2, fun m => ⟨grown x m, m⟩⟩
  rw [← total_perm (split.map f), List.map_append, total_append, total_perm (old.map f)]

/-! ## Parts of the bounds -/

theorem loPart_le_hiPart (b : Truth) (v : Int) : loPart b v ≤ hiPart b v := by
  cases b <;> simp only [loPart, hiPart] <;> omega

theorem loPart_kept (b b' : Truth) (v : Int) (keep : (b = .true → b' = .true) ∧ (b = .false → b' = .false)) :
    loPart b v ≤ loPart b' v := by
  cases b with
  | true => rw [keep.1 rfl]; simp [loPart]
  | false => rw [keep.2 rfl]; simp [loPart]
  | unknown => cases b' <;> simp only [loPart] <;> omega

theorem hiPart_kept (b b' : Truth) (v : Int) (keep : (b = .true → b' = .true) ∧ (b = .false → b' = .false)) :
    hiPart b' v ≤ hiPart b v := by
  cases b with
  | true => rw [keep.1 rfl]; simp [hiPart]
  | false => rw [keep.2 rfl]; simp [hiPart]
  | unknown => cases b' <;> simp only [hiPart] <;> omega

theorem loPart_nonneg (b : Truth) (v : Int) (h : 0 ≤ v) : 0 ≤ loPart b v := by
  cases b <;> simp only [loPart] <;> omega

/-! ## Comparing an interval -/

/-- `x` is at most `y`, as lower bounds (`none` is −∞). -/
def LoLe : Option Int → Option Int → Prop
  | none, _ => True
  | some a, some b => a ≤ b
  | some _, none => False

/-- `x` is at most `y`, as upper bounds (`none` is +∞). -/
def HiLe : Option Int → Option Int → Prop
  | _, none => True
  | some a, some b => a ≤ b
  | none, some _ => False

/-- The interval is not empty. -/
def Nonempty (lo hi : Option Int) : Prop := ∀ a b, lo = some a → hi = some b → a ≤ b

theorem allIn_mono (op : Op) (x : Int) {lo hi lo' hi' : Option Int} (hl : LoLe lo lo') (hh : HiLe hi' hi)
    (ne : Nonempty lo' hi') (h : allIn op lo hi x = true) : allIn op lo' hi' x = true := by
  cases op <;> cases lo <;> cases hi <;> cases lo' <;> cases hi' <;>
    simp_all [allIn, LoLe, HiLe, Nonempty] <;> omega

theorem noneIn_mono (op : Op) (x : Int) {lo hi lo' hi' : Option Int} (hl : LoLe lo lo') (hh : HiLe hi' hi)
    (ne : Nonempty lo' hi') (h : noneIn op lo hi x = true) : noneIn op lo' hi' x = true := by
  cases op <;> cases lo <;> cases hi <;> cases lo' <;> cases hi' <;>
    simp_all [noneIn, LoLe, HiLe, Nonempty] <;> omega

theorem not_both (op : Op) (x : Int) {lo hi : Option Int} (ne : Nonempty lo hi)
    (ha : allIn op lo hi x = true) (hn : noneIn op lo hi x = true) : False := by
  cases op <;> cases lo <;> cases hi <;> simp_all [allIn, noneIn, Nonempty] <;> omega

/-- A comparison of an interval that is `TRUE` or `FALSE` stays so when the interval narrows. -/
theorem cmpI_kept (op : Op) (x : Int) {lo hi lo' hi' : Option Int} (hl : LoLe lo lo') (hh : HiLe hi' hi)
    (ne : Nonempty lo' hi') :
    (cmpI op lo hi x = .true → cmpI op lo' hi' x = .true) ∧
      (cmpI op lo hi x = .false → cmpI op lo' hi' x = .false) := by
  have all := allIn_mono op x hl hh ne
  have none := noneIn_mono op x hl hh ne
  have both := not_both op x ne
  unfold cmpI
  cases ha : allIn op lo hi x <;> cases hn : noneIn op lo hi x <;>
    cases ha' : allIn op lo' hi' x <;> cases hn' : noneIn op lo' hi' x <;> simp_all

/-- A single value compared as an interval is RFC 0008's comparison. -/
theorem cmpI_point (op : Op) (n x : Int) : cmpI op (some n) (some n) x = compare op (.num n) (.num x) := by
  cases op <;> simp only [cmpI, allIn, noneIn, Verified.Contract.compare, Truth.of, decide_eq_true_eq,
    beq_iff_eq, bne_iff_ne, ne_eq] <;> repeat' split
  all_goals first | rfl | (exfalso; omega)
end WCL2K2
