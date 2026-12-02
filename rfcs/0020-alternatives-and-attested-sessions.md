# RFC 0020: Alternatives, and attested sessions as evidence

|            |                                                                                                                                                                                                                                                                                                                          |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RFC        | 0020                                                                                                                                                                                                                                                                                                                     |
| Status     | Draft                                                                                                                                                                                                                                                                                                                    |
| Author     | Zin Nam                                                                                                                                                                                                                                                                                                                  |
| Created    | 2026-12-02                                                                                                                                                                                                                                                                                                               |
| Revised    | 2026-12-02, after Srishti's review in this RFC's pull request (wvp#63): declared kinds kept out of aggregates' bodies and `appliesWhen`, and never in conflict; sessions keyed by item and signer; custody as two properties; the signer as a key's digest; a binding as of the cutoff, and revocation; examples pinned down |
| Affects    | Work Contract Language 2 (RFC 0008): a requirement may be a list of **alternatives**, and its result says the value of each; a kind may be marked `declared`, and may name the field that holds its signer (`signedBy`); an environment's fact may carry its `signer`, a key's digest, which admission sets; the contract artifact carries a pair of examples per alternative. New: two record shapes, `session-attestation-1` and `session-key-1`. Nothing else changes |
| Supersedes | Nothing                                                                                                                                                                                                                                                                                                                  |

Agents now do work under rules that let evidence stand in for a person's approval: a change is accepted without a reviewer when it stays in a routine class and an attested agent session produced every part of it. This RFC adds what the protocol needs to state such a rule and to rely on its result, for any system of record. A requirement may hold **alternatives** ("approved, or every part routine and attested"), decided in strong Kleene logic like `or`, with a result that says which alternative held, and with examples that show each alternative can carry the requirement alone and can fail. An **attested session** is evidence like any other: a harness signs a record per work item its session produced, and a contract binds it to the work and to the key that signed it, as of the time asked about. A **declared** kind, whatever the work's author writes about it, can only take `TRUE` away.

## Motivation

A rule that needs a person for every change can't describe work that agents do and that is accepted within signed rules, where people review the rule, a sample afterwards, and the exceptions. Writing the other kind of rule today runs into four gaps:

| #   | Today                                                                                                                                                                                       | What goes wrong                                                                                                                               |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| G1  | "Approved, or the evidence holds" is one `or`. The result gives the requirement's value only                                                                                                | A relying party, an auditor among them, can't tell a change a person approved from one that passed on evidence                                |
| G2  | Nothing shows that each branch of such an `or` can hold, or that none holds whatever the evidence                                                                                           | A branch that can never hold, or always does, is approved without anyone seeing it                                                            |
| G3  | A record's fields are what its source wrote. A record can name any key as the one that made it                                                                                              | A contract can't compare the keys behind two records (the harness that wrote a change and the one that reviewed it), or bind a key to anything |
| G4  | Some records are only what the work's author says about the work: a label they set, a line they wrote in a message. A contract can use them like any other                                  | The author can make a requirement hold by writing a line                                                                                      |

## What changes

### 1. Alternatives

A requirement is either today's `{ "id", "predicate" }` or:

```json
{
  "id": "APPROVED_OR_ATTESTED",
  "alternatives": [
    { "id": "APPROVED", "predicate": <predicate> },
    { "id": "ATTESTED", "predicate": <predicate> }
  ]
}
```

**Static rules,** beside Language 1's section 5 and RFC 0008's:

- A requirement has `predicate` or `alternatives`, never both (`CONTRACT_MALFORMED` otherwise, as for any object not of the language's forms; case 621).
- `alternatives` holds **two to eight** alternatives (620, 623; eight is case 660), each `{ "id", "predicate" }`, their ids names as the language defines them, strictly ascending (622).
- Each alternative's predicate follows the rules of a requirement's predicate: it is evaluated with nothing bound, its quantifiers nest at most three deep, and its nodes count toward the limit of 512 nodes and toward _s_ in the work bound.

**The value** of a requirement with alternatives is the strong Kleene `or` of its alternatives' values, as Language 1 section 7 defines `or` for several arguments:

| The alternatives                       | The requirement |
| -------------------------------------- | --------------- |
| at least one `TRUE`                    | `TRUE`          |
| every one `FALSE`                      | `FALSE`         |
| none `TRUE`, at least one `UNKNOWN`    | `UNKNOWN`       |

- **What is evaluated,** as RFC 0008 says: every alternative, whatever the others' values. An alternative that is `TRUE` doesn't spare another's terms from the arithmetic range.
- **The result** gives such a requirement's alternatives beside its value: `{ "id", "value", "alternatives": [{ "id", "value" }, …] }`, in the contract's order. A requirement without alternatives is reported as today.
- **The decision** is unchanged: it reads each requirement's value.
- **With RFC 0012,** if it is adopted: `appliesWhen` applies to the requirement as a whole. A requirement that doesn't apply still lists its alternatives' values, since every term is evaluated.

### 2. Examples: each alternative can carry the requirement, and can fail

Whether an alternative can ever hold is a satisfiability question, which no verifier should need a solver for. So the parties are shown, and every reader can check, a **pair of examples** per alternative, each an environment the evaluator decides:

- **`holds`:** an environment in which the contract is `SUPPORTED`, this alternative is `TRUE`, and every other alternative of its requirement is `FALSE` or `UNKNOWN`. This alternative alone can carry its requirement, together with every other requirement.
- **`fails`:** an environment in which every other requirement is `TRUE` (or, with RFC 0012, `NOT_APPLICABLE`), this requirement applies, and this alternative is `FALSE`. The alternative is not vacuous where it matters.

**In the artifact.** The contract artifact of a contract with alternatives gains `examples`: `[{ "requirement", "alternative", "holds", "fails" }, …]`, one entry per alternative, in the contract's order, each environment of Language 1 section 6's form. Its identifier is Language 2's artifact's (`work-contract-artifact-2`, unless Language 2's specification names it first; open question 1). The examples are **outside the digest**, beside `acknowledgements` and `approvals`: the parties approve the contract, and the examples show them what it does. An artifact can be produced only when every alternative has both.

**Reading an artifact** evaluates each example after every check Language 1 section 10 makes, the contract's own refusals first. An example the evaluation refuses (any refusal of Language 1 section 8, or RFC 0008's `ARITHMETIC_RANGE`), or that doesn't decide as its role says, refuses the artifact with `EXAMPLE_MISMATCH`, the last refusal in the order.

**What an example shows.** That the contract's text lets an alternative hold and fail, not that the world will: an example may list a kind complete that no source would (sessions, section 5), and it holds no real records. The parties judge whether an example is one that can happen. Finding examples is a tool's work: a bounded search, a tableau, a person. An alternative no tool finds a `holds` example for gets no artifact; that is not a proof it can't hold, and the protocol claims none.

### 3. Declared kinds

A kind may carry `"assurance": "declared"`: its records are only what the work's author says about the work, as the system of record passes it on. `declared` is the only value a contract carries; any other is `CONTRACT_MALFORMED` (629). Labels a producer gives its kinds for its own purposes (observed, measured, attested) stay outside the contract: only `declared` changes what a contract may do with a kind.

**Static rules.** Put each requirement's predicate, and each alternative's, in negation normal form: `not` pushed inward through `and`, `or` and the quantifiers by De Morgan's laws, which hold in strong Kleene logic, and into comparisons by their opposite operator (`eq` and `ne`, `lt` and `ge`, `le` and `gt`). Then, otherwise `CONTRACT_ILL_FORMED`:

1. **Only universals** range over a declared kind (624, 625).
2. **No aggregate ranges over one, or contains one.** No quantifier or aggregate over a declared kind appears anywhere inside an aggregate's body, at any depth, whatever its form there (626, 650). A count isn't monotone in its body: `count i in item where (forall l in label: l.item ≠ i.id) cmp le 0` drops as labels are added, so `le 0` can turn `TRUE`. RFC 0011's aggregate terms are aggregates too.
3. **With RFC 0012, nothing declared in `appliesWhen`.** No quantifier over a declared kind appears in a requirement's `appliesWhen` (651). A requirement whose condition is `FALSE` drops out of the decision, so a declaration that falsifies it would switch the requirement off; one that makes it hold could turn a `NOT_APPLICABLE` contract `SUPPORTED`.

These are restrictions, not polarity rules. Polarity through a count depends on its comparison (`ge` and `gt` one way, `le` and `lt` the other, `eq` and `ne` both) and, with RFC 0011, on its `than`; through `appliesWhen` it depends on which of two decisions a reader counts as a pass. A ban is one rule every implementation checks alike, and no contract this RFC knows of needs more (Alternatives).

**Declarations are never in conflict.** Language 1's step 5 doesn't apply to a declared kind: every accepted fact of it is a record of its own, and two facts with one key and different fields are not a conflict and don't open the kind (634). Only universals range over a declared kind, so a record listed twice changes no value, and a second, conflicting declaration can't take the first away: without this rule, it would turn 631's `CONTRADICTED` into `UNDETERMINED`.

**What follows,** to be proved (Formal semantics): adding facts of a declared kind never raises the value of a requirement or an alternative in the order `FALSE` < `UNKNOWN` < `TRUE`, and never changes whether a requirement applies. So a declaration can only move a decision toward `CONTRADICTED`. Erasing every universal over a declared kind (replacing it by `TRUE`) never lowers a value. Absence counts only where the kind is listed complete: a missing declaration can't otherwise be told from one left out (632).

**Who says a kind is declared** is the contract, which the parties approve. A system model ([RFC 0015](https://github.com/dekrops/wvp/pull/58)) could say that a source's records of a kind are only declared; requiring the mark there is RFC 0015's (open question 4).

### 4. Records that name their signer

A kind may carry `"signedBy": "<field>"`, naming one of its fields, which must be a non-optional `text` field (`CONTRACT_ILL_FORMED` otherwise: 627, 628, 652).

- **An environment's fact** may carry `signer`: the **digest of the key** that signed the statement it came from, `sha-256:` and 64 lowercase hex digits, the SHA-256 of the DER SubjectPublicKeyInfo that the relying party's registry binds to the statement's `signature.keyId` ([evidence statements](../docs/spec/evidence-statement-v1.md)). Admission sets it, never the body (Compatibility). A fact whose `signer` is anything else is `ENVIRONMENT_MALFORMED` (653, 654).
- **Acceptance** (Language 1 section 7, step 2) also **ignores** a fact of a kind with `signedBy` that has no `signer`, or whose named field isn't a JSON string equal to its `signer`, code point for code point (610, 611). Acceptance comes before conformance (step 3), so the field is compared as the fact carries it: a field that is missing, not a string, or longer than a text may be is not the signer, and the fact is ignored, never refused. Like any ignored fact, it is listed and establishes nothing, and it takes part in no conflict (619).
- A `signer` on a fact whose kind has no `signedBy` is never read (645).

**A key, not a name.** A `keyId` is a name in one registry: two relying parties can give one key two names, and over a registry's versions one name can come to mean another key. The digest names the key itself, in every registry and at every time, so a record that binds a key (section 5) binds the key.

So a record can't claim a key that didn't sign it, and a contract can compare the keys behind two records, or bind a key to other evidence. A fact is ignored rather than the environment refused, so a statement someone else injects can't block a decision.

### 5. Two record shapes

A **record shape** is a published set of fields and a key that a contract's kind may follow, so that records from any producer fit any contract that uses it. A kind follows a shape by declaring exactly its fields, types, key and `signedBy`, under any name. The language doesn't check shapes.

**`session-attestation-1`:** one record per work item an agent session produced and key that signed it, signed by the harness that ran the session.

| Field           | Type           | Key | Meaning                                                                                                                       |
| --------------- | -------------- | --- | ----------------------------------------------------------------------------------------------------------------------------- |
| `item`          | text           | yes | the work item, by a name that means it in every system: its content digest, spelled so that its algorithm is known (an object id, whose length gives it; `sha-256:` and the digest of a document version or a request), or a URI under its system of record's authority. A name unique only within one system, such as a sequence number, is not an `item` |
| `signer`        | text           | yes | the digest of the key that signed the statement (section 4); the kind's `signedBy`                                            |
| `session`       | text           |     | the harness's identifier of the session                                                                                       |
| `harness`       | text           |     | the harness's name, as `session-key-1` names the harness a key is installed in                                                |
| `model`         | text, optional |     | the model the session ran when it produced the item, as the harness knows it; absent when it doesn't                         |
| `configuration` | text           |     | `sha-256:` and 64 hex digits: the digest of a document, defined by the harness, of what shaped the session, its version included |
| `operator`      | text           |     | the account that started the session, as the system of record names accounts                                                  |

- **One record per item and key.** Each key's claims are its own: another key's record for the same item is another record, never a conflict (618), so no registered key can hold someone else's item. Which key's record counts is the contract's to say, by binding the signer to the work's author (below). Two records from one key for one item that differ are a conflict, and under `conflicts: unknown` neither counts (616). A harness that signs an item again signs the same fields, and the two are one record (640).
- **Why the signer, not the operator.** Keyed by the item alone, any registered key could sign a record for another's item and turn their decision `UNDETERMINED` through a conflict. Binding the item to its operator wouldn't stop it: the operator is a field the harness writes, so a key could name another's operator and conflict with them. The signer is the one field no key can write for another.
- **No time of its own.** When a harness says it signed is its own word, as is a statement's `observedAt`, and nothing here may rest on it (Revocation and time). With no time in the record, signing again changes nothing.
- **The statement** is an evidence statement with a `record` body, as wvp-0.2 section 2 reads one, from a source the relying party's registry authorizes the harness's key for. The protocol defines no statement type for it.
- **Sessions are never listed complete.** No harness can say it holds every session there is. This is a rule of the shape, which a verifier can't check, since the language doesn't know which kind follows a shape. A contract that reads sessions only through `exists`, as the vectors' does, doesn't depend on it: an `exists` is `TRUE` only on a record, never on a listing, and a completeness statement could only turn its `UNKNOWN` into `FALSE`, which lets nothing through. A contract that reads sessions under `forall` does depend on it, and must take sessions only from sources it trusts not to list them complete.

**`session-key-1`:** which session keys stand for whom, and how they are kept, as a party the relying party trusts for it states them (the people who approve the rules, say). The **binding source**.

| Field              | Type | Key | Meaning                                                                                                                                                 |
| ------------------ | ---- | --- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `key`              | text | yes | a session key's digest, spelled as a fact's `signer`                                                                                                     |
| `operator`         | text |     | the account the key attests for                                                                                                                          |
| `harness`          | text |     | the harness it is installed in, by name                                                                                                                  |
| `agentExcluded`    | bool |     | no process the agent's session runs, and nothing it can read or reach, can cause the key to sign: the harness signs from a place the agent can't enter, or each signature needs a person's presence the agent can't give |
| `operatorExcluded` | bool |     | the operator can't cause the key to sign outside the harness's run: it is held by a workload's identity (a job or a runtime) whose definition the operator can't change alone |
| `asOf`             | time |     | when the binding held, as the binding source states it                                                                                                   |

**Custody is two properties, not a scale.** Who can cause a signature is two questions: can the agent, and can the operator. The draft's single integer mixed them with where the key is kept, so a higher number could exclude fewer people: a key in hardware that signs without a person's touch keeps nobody out, since any process of the operator, the agent's tools included, can ask it to sign. Custody is ordered as the pair is, property by property: a key's custody is **at least** another's when it excludes everyone the other does. The four points form a lattice:

| `agentExcluded` | `operatorExcluded` | For example                                                                        |
| --------------- | ------------------ | ---------------------------------------------------------------------------------- |
| false           | false              | a file the operator's account can read; hardware that signs without a touch         |
| true            | false              | a signer outside the agent's sandbox; hardware that needs a touch per signature    |
| false           | true               | a workload's identity the agent runs inside and can use                             |
| true            | true               | a workload's identity, under a protected definition, that the agent can't reach    |

The middle two don't compare. "At least out of the agent's reach" is `k.agentExcluded = true`, whatever the other property; a contract states each property it needs by equality, never by comparing numbers (614, 643). Whether a key can be copied is not a third property: a key the agent or the operator could copy, they could use, and that is in the two answers; a key stolen by anyone else is the binding source's to revoke.

**Binding a session to the work** is the contract's, in ordinary predicates. The vectors' attested alternative says: every item of the change asked about is in the routine class; and each has a session that is at once the author's and signed by a key bound to the author, for the harness the session names, out of the agent's reach, as of the cutoff:

```text
forall i in item: i.change ≠ change or i.class = "routine"
and
forall i in item: i.change ≠ change or
  exists s in session: s.item = i.id
    and (exists c in change: c.id = change and c.author = s.operator)
    and (exists k in sessionKey: k.key = s.signer and k.operator = s.operator and k.harness = s.harness
                                 and k.agentExcluded = true and k.asOf ≥ cutoff)
```

The author check and the key check read the **same** session `s`. Written as two separate universals, one record could satisfy the author check and another the key check: a key bound to Eve, signing a record for Ana's item, and a second key of Eve's, signing one that names Ana as operator. Three quantifiers deep, as the language allows.

**Revocation and time.**

- **Times a signer chooses prove nothing.** A statement's `observedAt` is not authenticated (evidence statements), and a harness writes what time it likes. So the registry's check that a key was valid at `observedAt` (that specification's step 9) doesn't tell a record signed before a key's compromise from one signed after: whoever holds a leaked key can date a record before its revocation. No time in this RFC is read as evidence of when something was signed.
- **A binding holds as of the cutoff.** `asOf` is the binding source's statement, and the binding source is the party the relying party trusts for it. A contract asks for `k.asOf ≥ cutoff`, as Language 1 asks a completeness statement to be as of the cutoff or later: a binding stated before the cutoff is no evidence that the key was bound at it (641). A binding source therefore states its bindings for each evaluation, or as often as cutoffs move, as it states its completeness. A stale binding added beside a current one for the same key conflicts with it, and neither counts (644).
- **Revocation is not stating the binding again.** From the first cutoff at which the binding source no longer states a key's binding, no record that key signed counts, whatever time it carries, those signed long before included: their times can't be trusted, so a record is worth exactly the binding behind it. A decision already taken at an earlier cutoff keeps its result: it was about the evidence as of that cutoff. RFC 0008's stability is along added evidence; a binding no longer stated is not added evidence, so a later evaluation of the same work, at a later cutoff, may decide differently, which is the point of revoking.
- **Rotation is the same.** A key retired without being compromised also stops counting at later cutoffs; work still open is attested again under its successor, or approved. A relying party with an authenticated ledger could keep counting what its ledger shows was entered before a key's removal, as RFC 0014 authorizes by position; that needs a record's ledger position in the environment, which this RFC doesn't define (open question 5).
- **Replay across systems.** An `item` means one item everywhere, so a record for one system's item can't be read as another's. The contract ties a record to the work through the system of record's own records of the work's items, never through the statement's `subject`.

## Outcomes that change

- **Contracts without alternatives, `assurance` or `signedBy`,** and environments whose facts carry no `signer`: none. They are decided as RFC 0008 decides them.
- **New contracts** are new forms, and a fact's `signer` a new member: a new language version (RFC 0001, invariant 2), or part of `work-contract-2` if this is accepted before its specification is published, as RFCs 0011 and 0012 propose for themselves (open question 1). The vectors' identifier, `work-contract-2`, follows that answer.
- **The artifact** of a contract with alternatives gains `examples`, and the refusal `EXAMPLE_MISMATCH`.

## Compatibility

- **A verifier of RFC 0008's Language 2 without this RFC** refuses such a contract as `CONTRACT_MALFORMED`: `alternatives`, `assurance` and `signedBy` are members Language 1 doesn't define, and unknown members are errors. It refuses an environment whose facts carry `signer` as `ENVIRONMENT_MALFORMED`. It never evaluates either with the alternatives, the declared rules or `signedBy` left out.
- **The package changes too.** A fact's `signer` is set by admission, which wvp-0.2 section 2 defines without it. So this RFC also changes admission, in the package version that carries Language 2 (RFC 0008: [RFC 0003](0003-wvp-0.3.md)'s wvp-0.3, or a small version of its own): each fact from a statement gets `signer`, the digest of the public key the verifier's registry binds to the statement's `signature.keyId`. A wvp-0.2 verifier refuses a package with a `work-contract-2` contract already.
- **Harnesses** sign session records as any source signs records; their keys go into the relying party's registry for the harness's source.
- **Relying parties** that bind keys to operators publish `session-key-1` records from a source they trust for it, as of each evaluation's cutoff, and name that source in their contracts.
- **A gate** that acts on a decision can say from the result which alternative let a change through, and should: a change that passed on evidence reads differently from one a person approved.

## Vectors

`0020/generate.py` writes them to `0020/vectors/work-contract/v2`, built on RFC 0008's generator. 48 cases:

- **Alternatives** (`600`–`609`): all nine combinations of an approval and an attested alternative. `TRUE` with the other `UNKNOWN` (600), `FALSE` (608) or `TRUE` (605); `FALSE` with `TRUE` (601), `FALSE` (602) or `UNKNOWN` (603, 607); `UNKNOWN` with `TRUE` (604), `FALSE` (606) or `UNKNOWN` (609). 603 and 607 are both `FALSE` and `UNKNOWN`: in 603 there is no approval, in 607 the only one is the author's own.
- **Signers and keys** (`610`–`619`): a record naming a key that didn't sign it, and one with no signer, ignored (610, 611); sessions by a key bound to someone other than the author (612), or naming an operator its key isn't bound to (613); a key the agent can reach (614); a key with no binding (615); one key signing two different records for one item, a conflict (616); another change's items not read (617); another key's record for the author's item, not a conflict (618); a mis-signed duplicate, ignored before conflicts (619).
- **Refusals** (`620`–`629`, `650`–`654`): one alternative, nine, out of order, and both forms in one requirement; an `exists`, a negated `forall` and a `count` over a declared kind; `signedBy` naming an undeclared, an optional or a non-text field; an `assurance` other than `declared`; a declared kind inside an aggregate's body, and in `appliesWhen` (with RFC 0012); a fact whose `signer` is a key's name, or a number.
- **Declared kinds** (`630`–`634`): nothing declared in a complete listing (`TRUE`); a declaration taking the alternative's `TRUE` away; a listing not declared complete (`UNKNOWN`); an approval that holds whatever was declared; two declarations with one key, kept both, so still `CONTRADICTED`.
- **Re-signing, time, custody** (`640`–`646`): an item signed twice alike, one record; a binding stated before the cutoff; a binding for another harness; a key that keeps the operator out but not the agent; a stale binding beside a current one, a conflict; a `signer` on a kind without `signedBy`, never read; two keys of the author's, both bound.
- **Limits** (`660`): eight alternatives.

**What checks them.** There is no Lean model of this RFC yet. The 33 cases with a result are computed by the generator's own evaluator of Language 1's predicates in strong Kleene logic, with this RFC's additions; the generator first checks that evaluator against all 39 published Language 1 cases with a result (their decisions, requirement values, ignored facts and conflicts, and that there are 39), and writes no case whose stated values it doesn't reproduce. That is a test of the generator, not a proof. The 15 refusals rest on this text. Vectors for `EXAMPLE_MISMATCH` wait for the artifact format of `work-contract-2`.

## Security considerations

This touches who may speak for what, and what a result may be relied on for, so it needs security review (RFC 0001, section 9.1). Srishti (GitHub `SrishtiCode`) reviewed the draft at `8089f5d` in this RFC's pull request; this revision answers that review and has not been reviewed again yet.

**The adversary** controls every byte of a package, holds any key the relying party registered for a source it controls (a harness on its own machine, say), and may be the author of the work, who writes what declared kinds report.

**What this prevents:**

- **A record claiming a key that didn't sign it.** `signedBy` ties the field to the key that signed the statement, by its digest, so a harness's record can't pass for another's (610, 611, 619).
- **A registered key holding someone else's work.** Records are keyed by item and signer, so another key's record for an item is another record, never a conflict (618).
- **Half a binding from each of two records.** The vectors' contract reads the author and the key from one session (section 5).
- **A declaration making something hold.** A declared kind only under `forall`, never in an aggregate or in `appliesWhen`, and never in conflict, can only lower a value (624 to 626, 631, 634, 650, 651).
- **A key used after its binding ends.** A binding counts only as of the cutoff, and a stale one added beside a current one cancels both (641, 644).
- **An unread way to `TRUE`.** The result names the alternative that held, and examples show the parties that each alternative can carry its requirement alone and can fail.
- **Missing evidence becoming a pass.** Unchanged: a missing session, or a missing approval in a listing nobody declared complete, is `UNKNOWN`.

**What it does not prevent:**

- **A session record is the harness's word.** It shows that a bound key signed it. Which model ran, under which configuration, and which items the session produced are what the harness says; a modified harness signs what it is made to sign.
- **Whoever can use a session key can sign any session.** With `agentExcluded` false that is the agent's own tools. Custody is the binding source's statement, not checked. Only `operatorExcluded` keeps the operator out, and only while the workload's definition is protected.
- **Produced in a session is not written by the model.** An operator can give the agent a change to commit.
- **The model is a name** the harness reports; the model's provider signs nothing here. A configuration digest means something only to a party that checked the document it names.
- **Two keys can be one person's,** and two accounts too. Comparing signers compares keys; binding them to operators compares accounts, not people.
- **Between a compromise and its revocation,** a leaked key's records count at every cutoff its binding is stated for. Decisions taken in that window keep their results.
- **A weak alternative is a weak contract.** Examples show an alternative can hold, not that it should. The parties approve each alternative as they approve a requirement.
- **The binding source.** `session-key-1` records are as honest, and as current, as the party that signs them.

## Formal semantics

None of this is in a Lean model yet. The work it implies, in `0020/formal`, under `formal/lean`'s rules (Lean 4.24, no Mathlib; no `sorry`, `admit`, custom axiom or `native_decide`; `check.sh` audits every theorem's axioms):

1. **Alternatives,** generic in the predicate language as RFC 0012's model is: a requirement as a predicate or a list of alternatives, its value, and the result. Theorems: `without_alternatives` (a contract without them is decided as before); `alternatives_is_or` (the value is the Kleene `or` of the alternatives'); `true_iff_some_true` and `false_iff_all_false`; `result_kept` and `decision_is_stable` along more evidence, for any stable predicate language, and `language_2_decision_is_stable` for RFC 0008's along `Settled`.
2. **Declared kinds:** negation normal form in the model, with `nnf_eval` (it doesn't change any value in strong Kleene logic, comparisons and the quantifiers' closed-kind rule included); polarity; step 5 without conflicts for declared kinds; and `declared_only_lowers` (with every quantifier over a declared kind universal in normal form and none inside an aggregate or a condition, adding facts of the kind never raises a requirement's or an alternative's value, nor changes whether a requirement applies, and erasing those universals never lowers one).
3. **`signedBy` in acceptance:** facts with a signer, `mis_signed_ignored`, and that acceptance is monotone along more evidence, so stability carries over.
4. **The vectors:** `Vectors.lean`, generated, proving each of the 33 cases with a result by `decide`, replacing the generator's own evaluator as the check.

Examples need nothing new: checking one is evaluation.

## Alternatives

- **Plain `or`.** No change to the language, but G1 and G2 stay: the result doesn't say which branch held, and nothing shows each branch can hold.
- **`appliesWhen`** (RFC 0012) for the evidence case. A requirement that doesn't apply is unchecked. A change that passes on evidence was checked, on other evidence; it should read as `TRUE` through its alternative, not as `NOT_APPLICABLE`.
- **A registry member binding keys to operators** (a change to the trust registry). It would need a new registry version and put per-contract policy into verifier configuration. `session-key-1` keeps the binding as evidence a contract reads, from a source it names.
- **A statement type for sessions** in `verified-evidence-statement-v1`. Every verifier would then need to know about sessions. A record shape needs nothing from a verifier but `signedBy`.
- **A solver in the protocol** for satisfiability. Examples are checked by evaluation alone; any tool may find them.
- **More assurance values** (`observed`, `attested`). Only `declared` changes what a contract may do with a kind; the others would be labels.
- **Refusing the environment** for a mis-signed record. Anyone who can get a statement into a package could then block a decision. Ignoring it fails closed without that.
- **Polarity through aggregates and `appliesWhen`,** instead of keeping declared kinds out of them (the review's other suggestion). Sound, but each comparison of each aggregate, and each reading of `NOT_APPLICABLE`, would need its own rule, in every implementation. It can be added later if a contract needs it; a ban can't be added later without refusing contracts that were accepted.
- **Conflicts for declared kinds as for any kind,** stated as a security consideration. A declaration could then still move a decision from `CONTRADICTED` to `UNDETERMINED`; keeping each fact costs nothing, since nothing counts a declared kind.
- **Sessions keyed by the item alone** (the draft's). Any registered key could hold anyone's item through a conflict (section 5).
- **Custody as one integer** (the draft's). Not ordered against the agent (section 5).
- **The signer as the statement's `keyId`** (the draft's). A name in one registry, not a key (section 4).
- **A time in the session record** (the draft's `at`). The signer's own, so it can't date anything, and a harness signing an item again with another time conflicted with itself.
- **Revocation by a complete listing of revoked keys.** A contract would read it with a `forall`, which needs the listing closed, and a package that left a revocation out of a closed listing would pass. Asking for a binding as of the cutoff needs nothing left out to be caught: an old binding just isn't current.

## Open questions

Decided in review (Srishti, in this RFC's pull request, at `8089f5d`), and moved into the sections above:

- *A declared kind passing through an aggregate's body or `appliesWhen`* (her point 1): kept out of both by static rules 2 and 3 (650, 651); conflicting declarations kept as records (634).
- *Sessions keyed by item alone* (2): keyed by item and signer (616, 618, 640), with the reason the operator wouldn't do.
- *Custody not ordered against the agent* (3): two properties, ordered property by property (614, 643).
- *`assurance` values other than `declared`* (4): only `declared` is ever in a contract; producers' labels stay outside it.
- *The signer a registry-local name* (5): a key's digest, set by admission (653, 654).
- *Key validity, revocation and time* (6): times signers choose prove nothing; a binding counts as of the cutoff; revocation and rotation (641, 644); items named globally.
- *Examples under-specified, and `fails` weaker than G2* (7): pinned down in section 2, renamed from "witnesses", which ledger-1 uses for checkpoints.
- *`signer` changes the package* (8): Compatibility names the package version.
- *Missing vectors and the generator* (9): every vector asked for is added; the generator compares ignored facts and conflicts too, and requires all 39 Language 1 cases.
- *Wording* (10): sessions never listed complete is a rule of the shape, which nothing's safety rests on for `exists`; the contract in section 5 is whole; the signer field's comparison and form are stated; "accepted" for "merges".

Still open:

1. **Into `work-contract-2`, or the next version?** As RFCs 0011 and 0012 ask for themselves.
2. **Examples:** in the artifact, or as cases the parties approve beside it?
3. **`session-key-1`:** should it carry the models and configurations a key may attest, or leave those to contracts?
4. **System models:** should RFC 0015's models be able to require `declared` for a source's kind, so a contract can't leave the mark out?
5. **Records entered before a revocation.** Should a relying party with an authenticated ledger (RFC 0014) be able to count a revoked key's records that the ledger shows were entered before its removal? That needs a ledger position in the environment, and a comparison with the binding's end.

## Decision

Not yet decided. Review by someone other than the author is required before it can be (RFC 0001, section 9.1); this revision is to be reviewed again.

## Implementation

Not yet implemented. The proposed vectors are in `0020/vectors`; the Lean model is still to be written (Formal semantics).
