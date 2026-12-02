# RFC 0020: Alternatives, and attested sessions as evidence

|            |                                                                                                                                                                                                                                                                                                                          |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RFC        | 0020                                                                                                                                                                                                                                                                                                                     |
| Status     | Draft                                                                                                                                                                                                                                                                                                                    |
| Author     | Zin Nam                                                                                                                                                                                                                                                                                                                  |
| Created    | 2026-12-02                                                                                                                                                                                                                                                                                                               |
| Affects    | Work Contract Language 2 (RFC 0008): a requirement may be a list of **alternatives**, and its result says the value of each; a kind may be marked `declared`, and may name the field that holds its signer (`signedBy`); an environment's fact may carry its `signer`; the contract artifact carries a pair of witnesses per alternative. New: two record shapes, `session-attestation-1` and `session-key-1`. Nothing else changes |
| Supersedes | Nothing                                                                                                                                                                                                                                                                                                                  |

Agents now do work under rules that let evidence stand in for a person's approval: a change merges without a reviewer when it stays in a routine class and an attested agent session produced every part of it. This RFC adds what the protocol needs to state such a rule and to rely on its result, for any system of record. A requirement may hold **alternatives** ("approved, or every part routine and attested"), decided in strong Kleene logic like `or`, with a result that says which alternative held, and with witnesses that show each alternative can hold and doesn't always. An **attested session** is evidence like any other: a harness signs a record per work item its session produced, and a contract binds it to the work and to the key that signed it. A **declared** kind, whatever the work's author writes about it, can only take `TRUE` away.

## Motivation

A rule that needs a person for every change can't describe work that agents do and merge within signed rules, where people review the rule, a sample afterwards, and the exceptions. Writing the other kind of rule today runs into four gaps:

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

- A requirement has `predicate` or `alternatives`, never both (`CONTRACT_MALFORMED` otherwise, as for any object not of the language's forms).
- `alternatives` holds **two to eight** alternatives, each `{ "id", "predicate" }`, their ids names as the language defines them, strictly ascending.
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

### 2. Witnesses: each alternative can hold, and doesn't always

Whether an alternative can ever hold is a satisfiability question, which no verifier should need a solver for. So the parties are shown, and every reader can check, a **pair of witnesses** per alternative, each an environment the evaluator decides:

- **`holds`:** an environment in which the contract is `SUPPORTED` and this alternative is `TRUE`. The alternative can hold together with every other requirement.
- **`fails`:** an environment in which this alternative is `FALSE`. The alternative is not vacuous.

The contract artifact (Language 1 section 10) of a contract with alternatives gains `witnesses`: `[{ "requirement", "alternative", "holds", "fails" }, …]`, one entry per alternative, in the contract's order. An artifact can be produced only when every alternative has both. Reading an artifact evaluates each witness; one that doesn't decide as its role says refuses the artifact (`WITNESS_FAILS`). Witness environments conform to the contract like any other and hold no real records.

Finding witnesses is a tool's work: a bounded search, a tableau, a person. An alternative no tool finds a `holds` witness for gets no artifact; that is not a proof it can't hold, and the protocol claims none.

### 3. Declared kinds

A kind may carry `"assurance": "declared"`: its records are only what the work's author says about the work, as the system of record passes it on. `declared` is the only value; any other is `CONTRACT_MALFORMED`.

**Static rule.** Put each requirement's predicate, and each alternative's, in negation normal form: `not` pushed inward through `and`, `or` and the quantifiers by De Morgan's laws, which hold in strong Kleene logic, and into comparisons by their opposite operator (`eq` and `ne`, `lt` and `ge`, `le` and `gt`). Then every quantifier over a declared kind must be a `forall`, and no aggregate may range over one. Otherwise `CONTRACT_ILL_FORMED`.

**What follows,** to be proved (Formal semantics): adding records of a declared kind never turns a requirement or an alternative `TRUE`, and replacing every universal over a declared kind by `TRUE` never turns a `TRUE` one into anything else. A declaration can only take `TRUE` away. Its absence counts only where the kind is listed complete: a missing declaration can't otherwise be told from one left out (case 632).

**Who says a kind is declared** is the contract, which the parties approve. A system model ([RFC 0015](https://github.com/dekrops/wvp/pull/58)) could say that a source's records of a kind are only declared; requiring the mark there is RFC 0015's (open question 4).

### 4. Records that name their signer

A kind may carry `"signedBy": "<field>"`, naming one of its fields, which must be a non-optional `text` field (`CONTRACT_ILL_FORMED` otherwise).

- **An environment's fact** may carry `signer`: the key ID of the statement it came from, as admission established it ([wvp-0.2](../protocols/wvp/v0.2/SPEC.md#2-from-signed-statements-to-an-environment) section 2: the statement's `signature.keyId`, never the body's), at most 1024 bytes of UTF-8.
- **Acceptance** (Language 1 section 7, step 2) also **ignores** a fact of a kind with `signedBy` whose named field isn't its `signer`, or that has no `signer`. Like any ignored fact, it is listed and establishes nothing.

So a record can't claim a key that didn't sign it, and a contract can compare the keys behind two records, or bind a key to other evidence. A fact is ignored rather than the environment refused, so a statement someone else injects can't block a decision.

### 5. Two record shapes

A **record shape** is a published set of fields and a key that a contract's kind may follow, so that records from any producer fit any contract that uses it. A kind follows a shape by declaring exactly its fields, types, key and `signedBy`, under any name. The language doesn't check shapes.

**`session-attestation-1`:** one record per work item an agent session produced, signed by the harness that ran it.

| Field           | Type           | Key | Meaning                                                                                                                       |
| --------------- | -------------- | --- | ----------------------------------------------------------------------------------------------------------------------------- |
| `item`          | text           | yes | the work item, as its system of record names it: a commit, a version of a document, the digest of a request                   |
| `session`       | text           |     | the harness's identifier of the session                                                                                       |
| `harness`       | text           |     | the harness and its version                                                                                                   |
| `model`         | text, optional |     | the model the session ran when it produced the item, as the harness knows it; absent when it doesn't                         |
| `configuration` | text           |     | `sha-256:` and 64 hex digits: the digest of a document, defined by the harness, of what shaped the session                    |
| `operator`      | text           |     | the account that started the session, as the system of record names accounts                                                  |
| `signer`        | text           |     | the key ID that signed the statement; the kind's `signedBy`                                                                   |
| `at`            | time           |     | when the harness signed it                                                                                                    |

- **One record per item.** Keyed by `item`, two sessions claiming one item are a conflict (Language 1 section 7, step 5): under `conflicts: unknown`, neither counts.
- **The statement** is an evidence statement with a `record` body, as wvp-0.2 section 2 reads one, from a source the relying party's registry authorizes the harness's key for. The protocol defines no statement type for it.
- **Sessions are never listed complete.** No harness can say it holds every session there is, so a missing session leaves an `exists` over them `UNKNOWN`, never `FALSE`.

**`session-key-1`:** which session keys stand for whom, as a party the relying party trusts for it states them (the people who approve the rules, say).

| Field      | Type | Key | Meaning                                                                                                                                                 |
| ---------- | ---- | --- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `key`      | text | yes | a session key's ID                                                                                                                                      |
| `operator` | text |     | the account the key attests for                                                                                                                         |
| `harness`  | text |     | the harness it is installed in                                                                                                                          |
| `custody`  | int  |     | how it is kept: `0`, readable by the operator's account and so by an agent's tools; `1`, out of the agent's reach; `2`, in hardware that won't export it; `3`, held by a workload's identity (a job or runtime), not a person's machine |

**Binding a session to the work** is the contract's, in ordinary predicates. The vectors' contract says: every item of the change asked about is in the routine class; each has a session whose `signer` is a key `session-key-1` lists for the session's `operator`, with `custody` at least 1; and that operator is the change's author:

```text
forall i in item: i.change ≠ change or
  exists s in session: s.item = i.id and
    exists k in sessionKey: k.key = s.signer and k.operator = s.operator and k.custody ≥ 1
```

## Outcomes that change

- **Contracts without alternatives, `assurance` or `signedBy`,** and environments whose facts carry no `signer`: none. They are decided as RFC 0008 decides them.
- **New contracts** are new forms, and a fact's `signer` a new member: a new language version (RFC 0001, invariant 2), or part of `work-contract-2` if this is accepted before its specification is published, as RFCs 0011 and 0012 propose for themselves (open question 1).
- **The artifact** of a contract with alternatives gains `witnesses`, and the refusal `WITNESS_FAILS`.

## Compatibility

- **A verifier that doesn't implement this** refuses such a contract as another version (invariant 3). It never decides one without its alternatives, or without ignoring a mis-signed record.
- **Harnesses** sign session records as any source signs records; their keys go into the relying party's registry for the harness's source.
- **Relying parties** that bind keys to operators publish `session-key-1` records from a source they trust for it, and name that source in their contracts.
- **A gate** that acts on a decision can say from the result which alternative let a change through, and should: a change that passed on evidence reads differently from one a person approved.

## Vectors

`0020/generate.py` writes them to `0020/vectors/work-contract/v2`, built on RFC 0008's generator. 30 cases:

- **Alternatives** (`600`–`607`): each combination of an approval and an attested alternative. `TRUE` with the other `UNKNOWN` (600, 604) or `FALSE` (601); both `TRUE` (605); both `FALSE` (602); `FALSE` and `UNKNOWN` (603, 607); `UNKNOWN` and `FALSE` (606).
- **Signers and keys** (`610`–`617`): a record naming a key that didn't sign it, and one with no signer, ignored (610, 611); a key registered for someone other than the author (612), or claiming an operator it isn't registered for (613); custody below the contract's (614); a key not registered (615); two sessions claiming one item, a conflict (616); another change's items not read (617).
- **Refusals** (`620`–`629`): one alternative, nine, out of order, and both forms in one requirement; an `exists`, a negated `forall` and a `count` over a declared kind; `signedBy` naming an undeclared or an optional field; an `assurance` other than `declared`.
- **Declared kinds** (`630`–`633`): nothing declared in a complete listing (`TRUE`); a declaration taking the alternative's `TRUE` away; a listing not declared complete (`UNKNOWN`); an approval that holds whatever was declared.

**What checks them.** There is no Lean model of this RFC yet. The 20 cases with a result are computed by the generator's own evaluator of Language 1's predicates in strong Kleene logic, with this RFC's two additions; the generator first checks that evaluator against every published Language 1 case it can read (39), and writes no case whose stated values it doesn't reproduce. That is a test of the generator, not a proof. The 10 refusals rest on this text. Vectors for `WITNESS_FAILS` wait for the artifact format of `work-contract-2`.

## Security considerations

This touches who may speak for what, and what a result may be relied on for, so it needs security review (RFC 0001, section 9.1). **No one other than the author has reviewed it yet.**

**The adversary** controls every byte of a package, holds any key the relying party registered for a source it controls (a harness on its own machine, say), and may be the author of the work, who writes what declared kinds report.

**What this prevents:**

- **A record claiming a key that didn't sign it.** `signedBy` ties the field to the statement's key, so a harness's record can't pass for another's (610, 611).
- **A declaration making a requirement hold.** A declared kind only under `forall` can only take `TRUE` away (624 to 626, 631).
- **An unread way to `TRUE`.** The result names the alternative that held, and witnesses show the parties that each alternative can hold and doesn't always.
- **Missing evidence becoming a pass.** Unchanged: a missing session, or a missing approval in a listing nobody declared complete, is `UNKNOWN`.

**What it does not prevent:**

- **A session record is the harness's word.** It shows that a registered key signed it. Which model ran, under which configuration, and which items the session produced are what the harness says; a modified harness signs what it is made to sign.
- **Whoever holds a session key can sign any session.** With custody `0` that is the operator and every process of theirs, an agent's tools included. Custody is the registry's statement, not checked. Only a workload's identity (`3`) keeps the operator out as well, and only while the workload's definition is protected.
- **Produced in a session is not written by the model.** An operator can give the agent a change to commit.
- **The model is a name** the harness reports; the model's provider signs nothing here. A configuration digest means something only to a party that checked the document it names.
- **Two keys can be one person's.** Comparing signers compares keys, not people.
- **A weak alternative is a weak contract.** Witnesses show an alternative can hold, not that it should. The parties approve each alternative as they approve a requirement.
- **The registry source.** `session-key-1` records are as honest as the party that signs them.

## Formal semantics

None of this is in a Lean model yet. The work it implies, in `0020/formal`, under `formal/lean`'s rules (Lean 4.24, no Mathlib; no `sorry`, `admit`, custom axiom or `native_decide`; `check.sh` audits every theorem's axioms):

1. **Alternatives,** generic in the predicate language as RFC 0012's model is: a requirement as a predicate or a list of alternatives, its value, and the result. Theorems: `without_alternatives` (a contract without them is decided as before); `alternatives_is_or` (the value is the Kleene `or` of the alternatives'); `true_iff_some_true` and `false_iff_all_false`; `result_kept` and `decision_is_stable` along more evidence, for any stable predicate language, and `language_2_decision_is_stable` for RFC 0008's along `Settled`.
2. **Declared kinds:** negation normal form in the model, with `nnf_eval` (it doesn't change any value in strong Kleene logic, comparisons and the quantifiers' closed-kind rule included); polarity; and `declared_only_takes_true_away` (with every quantifier over a declared kind universal in normal form, adding its records never makes a predicate `TRUE`, and erasing those universals never lowers a `TRUE`).
3. **`signedBy` in acceptance:** facts with a signer, `mis_signed_ignored`, and that acceptance is monotone along more evidence, so stability carries over.
4. **The vectors:** `Vectors.lean`, generated, proving each of the 20 cases with a result by `decide`, replacing the generator's own evaluator as the check.

Witnesses need nothing new: checking one is evaluation.

## Alternatives

- **Plain `or`.** No change to the language, but G1 and G2 stay: the result doesn't say which branch held, and nothing shows each branch can hold.
- **`appliesWhen`** (RFC 0012) for the evidence case. A requirement that doesn't apply is unchecked. A change that passes on evidence was checked, on other evidence; it should read as `TRUE` through its alternative, not as `NOT_APPLICABLE`.
- **A registry member binding keys to operators** (a change to the trust registry). It would need a new registry version and put per-contract policy into verifier configuration. `session-key-1` keeps the binding as evidence a contract reads, from a source it names.
- **A statement type for sessions** in `verified-evidence-statement-v1`. Every verifier would then need to know about sessions. A record shape needs nothing from a verifier but `signedBy`.
- **A solver in the protocol** for satisfiability. Witnesses are checked by evaluation alone; any tool may find them.
- **More assurance values** (`observed`, `attested`). Only `declared` changes what a contract may do with a kind; the others would be labels.
- **Refusing the environment** for a mis-signed record. Anyone who can get a statement into a package could then block a decision. Ignoring it fails closed without that.

## Open questions

1. **Into `work-contract-2`, or the next version?** As RFCs 0011 and 0012 ask for themselves.
2. **Witnesses:** in the artifact, or as cases the parties approve beside it?
3. **`session-key-1`:** should it carry the models and configurations a key may attest, or leave those to contracts?
4. **System models:** should RFC 0015's models be able to require `declared` for a source's kind, so a contract can't leave the mark out?

## Decision

Not yet decided. Review by someone other than the author is required before it can be (RFC 0001, section 9.1).

## Implementation

Not yet implemented. The proposed vectors are in `0020/vectors`; the Lean model is still to be written (Formal semantics).
