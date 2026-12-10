import WCL2.Semantics

/-!
RFC 0009's `kleene-2` in RFC 0008's full model: Language 2's requirements, with every aggregate
read as an interval [lo, hi] and compared with its bound as RFC 0009 says. Everything other than
an aggregate is evaluated as under `kleene-1` (`WCL2.Pred.eval`). `none` as a lower bound is −∞,
as an upper bound +∞.
-/

namespace WCL2K2

open Verified.Contract
open WCL2 (Aggregate Judged number selected uniq)

/-- Each numeric field's declared `minimum`, by kind and field. Contract data: the same in every
    environment. -/
abbrev Minimums := String → String → Option Int

/-- A sum of whole numbers. -/
def total : List Int → Int
  | [] => 0
  | x :: rest => x + total rest

/-- What a record adds to `count` (1) or to `sum` (its field). The typing makes a summed field a
    number on every record; a value that is not one is read as 0, which only an ill-typed
    contract could reach. -/
def amount : Aggregate → Record → Int
  | .sum field, record => (number (record.get field)).getD 0
  | _, _ => 1

/-- What a record adds to the lower bound: its amount if the body holds, its amount if negative
    when the body is unknown, nothing if the body fails. -/
def loPart (body : Truth) (v : Int) : Int :=
  match body with
  | .true => v
  | .unknown => min v 0
  | .false => 0

/-- What a record adds to the upper bound. -/
def hiPart (body : Truth) (v : Int) : Int :=
  match body with
  | .true => v
  | .unknown => max v 0
  | .false => 0

/-- An open kind has a finite lower bound only for `count`, and for a `sum` whose field declares
    a `minimum` of at least 0: a record not yet seen can then only add. -/
def boundsOpen (minimums : Minimums) (kind : String) : Aggregate → Bool
  | .sum field =>
    match minimums kind field with
    | some k => decide (0 ≤ k)
    | none => false
  | _ => true

/-- The values of `field` over the records the body holds for. -/
def trueValues (field : String) (judged : Judged) : List (Option Value) :=
  (selected judged).map (·.get field)

/-- The values of `field` over the records the body holds for or may hold for. -/
def possibleValues (field : String) (judged : Judged) : List (Option Value) :=
  ((judged.filter fun pair => decide (pair.2 ≠ .false)).map (·.1)).map (·.get field)

/-- The lower bound of an aggregate. -/
def lower (minimums : Minimums) (kind : String) (closed : Bool) (fn : Aggregate) (judged : Judged) :
    Option Int :=
  match fn with
  | .countDistinct field => some (uniq (trueValues field judged)).length
  | _ =>
    if closed = true ∨ boundsOpen minimums kind fn = true then
      some (total (judged.map fun pair => loPart pair.2 (amount fn pair.1)))
    else none

/-- The upper bound of an aggregate: finite only over a closed kind. -/
def upper (closed : Bool) (fn : Aggregate) (judged : Judged) : Option Int :=
  if closed = true then
    match fn with
    | .countDistinct field => some (uniq (possibleValues field judged)).length
    | _ => some (total (judged.map fun pair => hiPart pair.2 (amount fn pair.1)))
  else none

/-- Every value in [lo, hi] satisfies `op x`. -/
def allIn : Op → Option Int → Option Int → Int → Bool
  | .le, _, some h, x => decide (h ≤ x)
  | .lt, _, some h, x => decide (h < x)
  | .ge, some l, _, x => decide (l ≥ x)
  | .gt, some l, _, x => decide (l > x)
  | .eq, some l, some h, x => decide (l = x ∧ h = x)
  | .ne, some l, some h, x => decide (x < l ∨ h < x)
  | .ne, some l, none, x => decide (x < l)
  | .ne, none, some h, x => decide (h < x)
  | _, _, _, _ => false

/-- No value in [lo, hi] satisfies `op x`. -/
def noneIn : Op → Option Int → Option Int → Int → Bool
  | .le, some l, _, x => decide (l > x)
  | .lt, some l, _, x => decide (l ≥ x)
  | .ge, _, some h, x => decide (h < x)
  | .gt, _, some h, x => decide (h ≤ x)
  | .eq, some l, some h, x => decide (x < l ∨ h < x)
  | .eq, some l, none, x => decide (x < l)
  | .eq, none, some h, x => decide (h < x)
  | .ne, some l, some h, x => decide (l = x ∧ h = x)
  | _, _, _, _ => false

/-- `[lo, hi] op x`: TRUE if every value in the interval satisfies it, FALSE if none does. -/
def cmpI (op : Op) (lo hi : Option Int) (x : Int) : Truth :=
  if allIn op lo hi x then .true else if noneIn op lo hi x then .false else .unknown

/-- An aggregate compared with its bound's value, over the records of `kind`, each with its body's
    value. A bound that is not a number makes the comparison unknown, as under `kleene-1`. -/
def aggVal (minimums : Minimums) (env : Env) (fn : Aggregate) (kind : String) (op : Op)
    (body : Record → Truth) (bound : Option Value) : Truth :=
  match number bound with
  | some x =>
    let judged : Judged := (env.records kind).map fun record => (record, body record)
    cmpI op (lower minimums kind (env.closed kind) fn judged) (upper (env.closed kind) fn judged) x
  | none => .unknown

/-- A requirement's value under `kleene-2`. -/
def eval (minimums : Minimums) (env : Env) : WCL2.Pred → Scope → Truth
  | .cmp op left right, scope => (WCL2.Pred.cmp op left right).eval env scope
  | .and left right, scope => (eval minimums env left scope).and (eval minimums env right scope)
  | .or left right, scope => (eval minimums env left scope).or (eval minimums env right scope)
  | .not arg, scope => (eval minimums env arg scope).not
  | .ex var kind body, scope =>
    let seen := Truth.any ((env.records kind).map fun record => eval minimums env body ((var, record) :: scope))
    if seen = .false ∧ env.closed kind = false then .unknown else seen
  | .all var kind body, scope =>
    let seen := Truth.all ((env.records kind).map fun record => eval minimums env body ((var, record) :: scope))
    if seen = .true ∧ env.closed kind = false then .unknown else seen
  | .agg fn var kind body op bound, scope =>
    aggVal minimums env fn kind op (fun record => eval minimums env body ((var, record) :: scope))
      (bound.eval env scope)

/-- The decision over a contract's requirements, as Language 1 decides it. -/
def evaluate (minimums : Minimums) (env : Env) (requirements : List WCL2.Pred) : Decision :=
  Verified.Contract.decide (requirements.map fun requirement => eval minimums env requirement [])

end WCL2K2
