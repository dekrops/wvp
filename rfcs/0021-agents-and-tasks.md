# RFC 0021: Agents and tasks as contract inputs

|            |                                                                                                                                                                                                                         |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RFC        | 0021                                                                                                                                                                                                                    |
| Status     | Draft                                                                                                                                                                                                                   |
| Author     | Srishti                                                                                                                                                                                                                 |
| Created    | 2026-12-10                                                                                                                                                                                                              |
| Affects    | New record shapes: `account-1` (which party an account or key stands for), `member-1` (a party in a group), `task-1` (a task a person signed for an agent), `task-item-1` and `task-limit-1` (what a task covers, and its limits), `task-state-1` (whether a task is still open); the reference form `task:<id>`; two input names a projection may use, `task` and `actor`. Nothing in the languages, the package, the registry or `request-1` changes |
| Supersedes | Nothing                                                                                                                                                                                                                 |

An agent acts in several systems at once: it calls an API through one, and opens a change for review in another. Each system knows it by its own account, and none knows why it is acting. This RFC adds what a contract needs to ask both questions the same way in every system: **who is acting**, as one party behind its accounts in each system, and **for what task**, as a task a person signed, with what it covers and its limits, that the action names. It adds record shapes and one reference form. A contract reads them as it reads any evidence, so the same signed task, named by the same reference, is recognized by contracts in two systems whose models carry the reference and the actor into the call.

## Motivation

| #   | Today                                                                                                       | What goes wrong                                                                                                                            |
| --- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| A1  | Each system names the actor by its own account                                                              | A contract can't say "this agent" across systems, and a relying party can't tell that two systems' actions were the same agent's            |
| A2  | Nothing says what an agent was asked to do                                                                  | A contract can say only what any agent may do, not what this task allows: "pay these three invoices", "change this module"                   |
| A3  | Where a task exists, it is the agent's own text, or a ticket's                                              | Whoever writes the text chooses what the agent is allowed. Nothing ties it to a person who asked, or limits it                              |
| A4  | A task in one system can't be found from another                                                           | Each system invents its own task reference, so an audit can't put a payment and a change under the same task                                 |

[RFC 0020](https://github.com/dekrops/wvp/pull/63)'s `signedBy` lets a record name the key that signed it, and its `session-key-1` binds keys to people through a source the relying party trusts. This RFC uses both for agents and tasks.

## What changes

Record shapes (RFC 0020 section 5: a published set of fields and a key that a contract's kind may follow), one reference form, and two input names.

**Bindings that are restated.** `account-1`, `member-1` and `task-state-1` are stated by a source as of each cutoff, as `session-key-1` is. Each has **`asOf`** in its key, meaning "this held through `asOf`", so a source's earlier statements of the same binding are other records, never a conflict with the current one (RFC 0020's case 644 is a conflict only because `session-key-1` keys a binding by its key alone). A contract asks for `asOf ≥ cutoff`: a statement that the binding holds through a time at or after the cutoff. A source that states bindings "through" a time a little ahead, and states them again before it passes, keeps them current; one that stops stating a binding revokes it from the first cutoff after its last `asOf`, with RFC 0020's consequences ("Revocation and time").

### 1. `account-1`: which party an account stands for

Stated by a **binding source** the relying party trusts for it (its people who approve the rules, or its identity provider).

| Field     | Type | Key | Meaning                                                                                                                                                   |
| --------- | ---- | --- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `account` | text | yes | an account, by a name that means it in every system: a URI under its system's authority, or a key's digest, spelled as a fact's `signer` (RFC 0020 section 4) |
| `asOf`    | time | yes | the binding holds through this time                                                                                                                       |
| `party`   | text |     | the party it stands for, by the binding source's own identifier                                                                                           |
| `kind`    | text |     | `agent` or `person`                                                                                                                                       |

- **One party, many accounts.** An agent that acts through an API gateway's account and through a code host's account has two `account-1` records with one `party`. A contract that names the party recognizes the agent in both systems, and a relying party reading two systems' evidence can join them on it.
- **An account means one account everywhere.** A name unique only within one system, such as a login, isn't an `account`. A URI under the system's authority is, and so is a key's digest.
- **A person's key is an account.** That is how a task's signer (section 3) is tied to a person.
- **Only accounts one party controls.** An account many parties can use (a shared bot account, a token several agents hold) stands for whoever holds it; a binding source binds only accounts that one party controls.

### 2. `member-1`: a party in a group

| Field   | Type | Key | Meaning                                  |
| ------- | ---- | --- | ---------------------------------------- |
| `party` | text | yes | the party, as `account-1` names parties  |
| `group` | text | yes | the group, by the binding source's name  |
| `asOf`  | time | yes | the membership holds through this time   |

Stated by a binding source, like `account-1`. A person who leaves a group stops being stated in it, and from the next cutoff their tasks no longer count for it.

### 3. `task-1`: a task a person signed for an agent

| Field      | Type | Key | Meaning                                                                                                                |
| ---------- | ---- | --- | ---------------------------------------------------------------------------------------------------------------------- |
| `task`     | text | yes | the task's identifier, chosen by whoever signs it: 22 to 64 of `A`–`Z`, `a`–`z`, `0`–`9`, `_` and `-`                    |
| `signer`   | text | yes | the digest of the key that signed the statement; the kind's `signedBy`                                                 |
| `agent`    | text |     | the party the task is for, as `account-1` names parties                                                                |
| `audience` | text |     | the relying party the task is for, by the identifier its registry carries                                              |
| `purpose`  | text |     | what the agent is asked to do, in words, for people; a contract doesn't read it                                         |
| `until`    | time |     | after this, the task allows nothing                                                                                     |

- **Signed by the person who asks.** `signedBy` makes the signer a key, not a name a field can claim (RFC 0020 section 4). A contract ties the key to a person with `account-1`. A task an agent signs for itself has the agent's key as its signer, and a contract that asks for a `person` sees it isn't one.
- **Which keys may sign tasks** is the registry's, as harness keys are in RFC 0020: it authorizes the keys for the task source. Who each key is, and what they may ask for, is evidence (`account-1`, `member-1`) and the contract's, so no policy goes into verifier configuration.
- **The identifier SHOULD carry at least 128 random bits** (22 characters of base64url do). It is the signer's choice, so two signers may choose one; a task is named fully by its identifier and its signer, and an audit joins on both.
- **One record per task and signer.** Another key's record with the same `task` is another record, never a conflict, so nobody can block a task by signing one of the same name. Two records from one key for one task that differ conflict, and under `conflicts: unknown` neither counts: a task can't be changed after it is signed, only replaced by a new one.
- **Every task expires.** `until` is required, so no task allows something forever by being left open. A contract asks for `t.until ≥ cutoff`. It isn't evidence of when the task was signed.
- **`audience`** keeps a task signed for one relying party from counting at another that happens to accept the same key. A contract asks for `t.audience` to be its own.

### 4. `task-item-1` and `task-limit-1`: what a task covers, and its limits

Both are signed by the task's signer (`signedBy`), and a contract reads only those whose `signer` is the task's. One signed by another key is another record, which the contract doesn't read.

**`task-item-1`:** one record per item the task covers ("these three invoices", "this module").

| Field    | Type | Key | Meaning                                                             |
| -------- | ---- | --- | ------------------------------------------------------------------- |
| `task`   | text | yes | the task                                                            |
| `signer` | text | yes | the task's signer; the kind's `signedBy`                            |
| `item`   | text | yes | an item, by a name that means it everywhere, as RFC 0020's `item` is |

**`task-limit-1`:** one record per named limit.

| Field    | Type                          | Key | Meaning                                         |
| -------- | ----------------------------- | --- | ----------------------------------------------- |
| `task`   | text                          | yes | the task                                        |
| `signer` | text                          | yes | the task's signer; the kind's `signedBy`        |
| `name`   | text                          | yes | the limit's name, as the contract names it: `maxAmount`, `maxLines` |
| `value`  | a numeric type (Language 2)   |     | the limit                                       |

The shape fixes every field's type but `value`'s, which is one of Language 2's numeric types (`int`, `decimal` of a scale, `money` of a currency and scale): a kind follows the shape by declaring the other fields exactly and `value` with the numeric type its contract compares it with. So a limit is compared with an input of the same type, as the language requires.

A limit holds **per action**. A task that allows 4,000.00 EUR per payment allows any number of them until `until`; a contract that needs fewer lists the items (`task-item-1`). A limit over all of a task's actions together needs a listing of the actions taken under the task, declared complete; it is left for later (open question 2).

### 5. `task-state-1`: whether a task is still open

Optional. A **task source** the relying party trusts for it (a work tracker, or an authenticated ledger, RFC 0014) states the tasks still open:

| Field    | Type | Key | Meaning                              |
| -------- | ---- | --- | ------------------------------------ |
| `task`   | text | yes | the task                             |
| `signer` | text | yes | its signer's key                     |
| `asOf`   | time | yes | the state holds through this time    |
| `state`  | text |     | `open`, `done` or `cancelled`        |

A contract that needs a task to be cancellable before its `until` asks for `s.state = "open" and s.asOf ≥ cutoff`. Cancelling is the task source stating `cancelled`, or no longer stating the task. A contract that doesn't read the kind relies on `until` alone.

### 6. The reference, and the two inputs

**The reference.** An action names its task by the text **`task:`** followed by the task's identifier, wherever its system carries text from the agent: an argument or header of an API call, a trailer in a change's message, a field of a ticket. It is the same text in every system.

**The inputs.** A contract that reads tasks has two inputs, by these names, both `text`:

- **`task`:** the identifier, without `task:`;
- **`actor`:** the account that acts, as `account-1` names accounts.

Each system's model ([RFC 0015](https://github.com/dekrops/wvp/pull/58)) says where in the action's call the two are, and the projection ([RFC 0016](https://github.com/dekrops/wvp/pull/59) section 2) reads them as it reads any input. This depends on RFC 0015 gaining the part of a model that describes actions and their calls, which RFC 0016 leaves to it (its open question 1). Two rules hold for every model:

- **The system writes `task`, by reading the reference.** The model takes the identifier from where the system carries the reference and puts it in the call; the projection reads it as is. A call whose action carries no reference has no `task` member, and under RFC 0016 it is refused before anything is decided (`NOT_PROJECTABLE`): a contract that reads tasks decides only actions that name one.
- **The system writes `actor`, never the agent.** It is the account the system authenticated for this action: the token an API gateway took, the account a code host records as having made the change. A call an agent writes itself can't carry `actor`, since an agent could name another agent's account and borrow its task; RFC 0016 already warns that a request asked by the agent, not the system, can't be relied on. The asker whose call carries `actor` is a gate (RFC 0018) or a system that authenticated the actor.

### 7. Contracts that read them

"Under a task a person in finance signed for this agent, still open and not expired, that lists this invoice and allows this amount", for a payment with `amount` of type `money` in EUR at scale 2 and `invoice` a text input:

```text
exists t in task: t.task = task and t.audience = "<this relying party>" and t.until ≥ cutoff
  and (exists a in account: a.account = actor and a.kind = "agent" and a.party = t.agent and a.asOf ≥ cutoff)
  and (exists p in account: p.account = t.signer and p.kind = "person" and p.asOf ≥ cutoff
         and (exists m in member: m.party = p.party and m.group = "finance" and m.asOf ≥ cutoff))
  and (exists i in taskItem: i.task = t.task and i.signer = t.signer and i.item = invoice)
  and (exists l in taskLimit: l.task = t.task and l.signer = t.signer and l.name = "maxAmount" and amount ≤ l.value)
```

The first four lines are the **task part**, the same in every contract that reads tasks; the last two are the payment's. A change in a code host is decided under a contract of its own, with the same task part and its own lines: every file the change touches lies under a path the task lists as an item, read with the code host's model's kinds. Both contracts recognize the same task by the same `task` and its signer, and the same agent by its two accounts' one party.

**One quantifier over the task.** Everything is read from the **same** task `t`, as RFC 0020 shows for sessions. Split into separate requirements, each with its own `exists t`, one task could satisfy the agent and signer checks and another, of the same identifier signed by someone else, supply a larger limit.

Quantifier depth is 3 (`t`, `p`, `m`), within the language's limit; the other quantifiers inside `t` are at depth 2.

## Outcomes that change

None. These are record shapes, a reference form and input names: a contract that follows them is decided as any contract over records is. Contracts using `signedBy` need RFC 0020.

## Compatibility

- **Verifiers** need nothing new beyond RFC 0020's `signedBy`. They don't check shapes.
- **Binding sources** publish `account-1` and `member-1` records through times ahead of each cutoff, as `session-key-1`'s do.
- **People who sign tasks** sign them, with their items and limits, as records, with a key the registry authorizes for the task source; the agent carries the reference.
- **System models** say where the reference and the actor are in a call. A model that predates this RFC carries neither, and a contract that reads them refuses its actions as `NOT_PROJECTABLE`.

## Vectors

In `0021/vectors/work-contract/v2`, written by `0021/generate.py` on RFC 0020's generator, section 7's requirements over:

- one task, two contracts: a payment through one system's account and a change through another's, both bound to one agent (`SUPPORTED` in both);
- an `actor` bound to another agent, or to no one, or bound through a time before the cutoff; an earlier binding beside the current one (not a conflict);
- a task for another agent, for another audience, past `until`; signed by an agent's key; signed by a person outside the group, or who left it;
- a limit or item signed by another key, ignored; an amount over the limit; no limit; an invoice the task doesn't list;
- two signers' tasks of one identifier, only the right one read; one signer's two different tasks of one identifier, a conflict;
- with `task-state-1`: cancelled, open through a time before the cutoff, none;
- a call with no `task`: `NOT_PROJECTABLE`.

Refusals add nothing: the shapes use only what RFC 0020 defines.

## Security considerations

- **The agent can't give itself a task.** A task is a record its signer signed; the contract checks that the signer is a person's key in the group, through bindings the agent can't write. An agent with its own key can sign task records, and they are tasks signed by an agent.
- **The agent can't borrow another's task.** The task names its agent's party, and `actor` is the account the system authenticated, never one the agent wrote (section 6). A model that let an agent write `actor` would break this; a relying party checks its models for it.
- **A reference is a claim.** The agent puts `task:<id>` where the system carries it. Naming a task proves nothing: the contract checks that it is for this actor's party, signed by a person in the group, for this relying party, and covers this action.
- **Bindings are their source's word.** A contract is as good as the sources it reads `account-1` and `member-1` from, and as current as their `asOf`.
- **Limits are per action.** A task with a per-payment limit and no items allows many payments until it expires. Contracts that pay should list items, keep `until` short, or read `task-state-1`.
- **Purpose is text.** A contract never reads `purpose`, so text in it can't change a decision. A relying party showing it to a person shows the signer's words.
- **Times.** `until` and `asOf` are statements, read only against the cutoff (RFC 0020, "Revocation and time").

## Formal semantics

Nothing new to prove: the shapes are records, and their reading is the language's. The vectors with a result are proved by `decide` in `0021/formal`, as RFC 0020 proposes for its own.

## Alternatives

- **The task in `request-1`,** as a member the decider reads. Then only systems whose agents ask before they act could carry it; a change in a code host is asked about by a gate, from what the system shows. Carrying the reference in the call, through the system's model, works the same for both, and needs no change to `request-1`.
- **The agent's identity as a registry member,** as RFC 0020 rejected for session keys: it would put per-contract policy in verifier configuration. `account-1` is evidence a contract reads, from a source it names.
- **Limits as fields of `task-1`.** A shape's fields are fixed (RFC 0020), so every new kind of limit would need a new shape. One record per limit needs none.
- **A task referenced by its statement's digest.** Unique without a chosen identifier, but 64 hex characters to carry in a message trailer, and a task couldn't be named before it was signed.
- **Bindings keyed without `asOf`,** as `session-key-1` is. Every restatement would then conflict with the last, and a source that restates for each cutoff would leave every binding `UNKNOWN` once two statements are in the store. RFC 0020's review could take the same change for `session-key-1`.

## Open questions

1. **Delegation:** an agent that hands part of a task to another agent. A task whose signer is an agent's key, naming the parent task, would say it; how many levels, and how a contract bounds the child by the parent's items and limits, is left for later.
2. **Limits over a task's actions together:** a sum over the actions taken under a task needs a listing of them declared complete, from a source that records them (an authenticated ledger, RFC 0014). With Language 2's aggregates it can be written; which source lists them, and how, needs its own RFC.
3. **Identifier form:** 22 to 64 characters fits a message trailer and an HTTP header. Should the form also allow a URI, for tasks a work tracker already names?

## Decision

_Pending._

## Implementation

The reference implementation is Counterplay: its API gateway puts the authenticated agent's account in `actor` and a declared argument's reference in `task`; its code host model reads the reference from a trailer and `actor` from the change's recorded author; and its console shows one task's actions across both. That is a Counterplay RFC once this is reviewed.
