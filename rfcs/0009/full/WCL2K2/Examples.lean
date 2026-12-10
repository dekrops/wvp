import WCL2K2.Theorems

/-!
Examples in RFC 0008's full model, decided by `decide`: where the payments seen so far already
settle a requirement over a kind no source declared complete, `kleene-2` decides it and `kleene-1`
does not. Nested in a quantifier, with `count`, with `distinct`, and with no or a negative
`minimum`, which leave it unknown.
-/

namespace WCL2K2.Examples

open Verified.Contract
open WCL2 (Aggregate)

def eur (n : Int) : WCL2.Term := .lit (.money "EUR" 2) (.num n)

def payment (id invoice : String) (amount : Int) (status : String) : Record :=
  ⟨[("amount", .num amount), ("id", .text id), ("invoice", .text invoice), ("status", .text status)]⟩

def approval (id approver : String) : Record :=
  ⟨[("approver", .text approver), ("id", .text id), ("invoice", .text "INV-1")]⟩

/-- Invoices closed; payments and approvals open. -/
def env : Env where
  inputs := fun n => if n = "invoice" then some (.text "INV-1") else none
  params := fun _ => none
  records := fun k =>
    if k = "invoice" then [⟨[("amount", .num 10050), ("id", .text "INV-1")]⟩]
    else if k = "payment" then
      [payment "P-1" "INV-1" 6000 "posted", payment "P-2" "INV-1" 4050 "posted", payment "P-3" "INV-2" 99999 "posted"]
    else if k = "approval" then [approval "A-1" "ana", approval "A-2" "ben"]
    else []
  closed := fun k => k = "invoice"

def ofInvoice (var : String) (target : WCL2.Term) : WCL2.Pred :=
  .cmp .eq (.field var "invoice") target

/-- Paid in full: Σ payments of the invoice ≥ its amount, inside the quantifier over invoices. -/
def paidInFull : WCL2.Pred :=
  .ex "i" "invoice" (.and (.cmp .eq (.field "i" "id") (.input "invoice"))
    (.agg (.sum "amount") "p" "payment" (ofInvoice "p" (.field "i" "id")) .ge (.field "i" "amount")))

/-- At most one posted payment. -/
def atMostOnePosted : WCL2.Pred :=
  .agg .count "p" "payment"
    (.and (ofInvoice "p" (.input "invoice")) (.cmp .eq (.field "p" "status") (.lit .text (.text "posted"))))
    .le (.lit .int (.num 1))

/-- Four eyes: at least two distinct approvers. -/
def twoApprovers : WCL2.Pred :=
  .agg (.countDistinct "approver") "a" "approval" (ofInvoice "a" (.input "invoice")) .ge (.lit .int (.num 2))

def minimumZero : Minimums := fun k f => if k = "payment" ∧ f = "amount" then some 0 else none
def noMinimum : Minimums := fun _ _ => none
def negativeMinimum : Minimums := fun k f => if k = "payment" ∧ f = "amount" then some (-100) else none

/-- 60.00 + 40.50 already cover 100.50, and a payment not yet seen can only add. -/
theorem paid_in_full : eval minimumZero env paidInFull [] = .true := by decide

/-- `kleene-1` cannot say: the payments are open. -/
theorem paid_in_full_kleene_1 : paidInFull.eval env [] = .unknown := by decide

/-- Without a minimum, an unseen payment could be negative. -/
theorem paid_in_full_no_minimum : eval noMinimum env paidInFull [] = .unknown := by decide

/-- A negative minimum bounds nothing: there may be any number of unseen payments. -/
theorem paid_in_full_negative_minimum : eval negativeMinimum env paidInFull [] = .unknown := by decide

/-- Two posted payments are already more than one: `count` needs no minimum. -/
theorem two_posted : eval noMinimum env atMostOnePosted [] = .false := by decide

theorem two_posted_kleene_1 : atMostOnePosted.eval env [] = .unknown := by decide

/-- Two distinct approvers are already seen. -/
theorem two_approvers : eval noMinimum env twoApprovers [] = .true := by decide

theorem two_approvers_kleene_1 : twoApprovers.eval env [] = .unknown := by decide

end WCL2K2.Examples
