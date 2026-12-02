#!/usr/bin/env python3
"""Writes the vectors proposed by RFC 0020 (alternatives, declared kinds, records that name their signer).

    python3 rfcs/0020/generate.py [--check]

Built on RFC 0008's generator (`rfcs/0008/generate.py`), which it imports for the shape of a case
and the helpers that write contracts. One output:

* `rfcs/0020/vectors/work-contract/v2/cases/6*`: the cases RFC 0020's Vectors section lists.

**What checks the expectations.** There is no Lean model of RFC 0020 yet (its Formal semantics says
what it needs). Until there is, every expectation with a result is computed here by a small
evaluator of Language 1's predicates under strong Kleene logic (section 7 of its specification),
with this RFC's additions: a fact of a kind with `signedBy` is ignored unless the named field is a
string equal to its `signer` (step 2); every accepted fact of a declared kind is a record of its
own, never a conflict (step 5); and a requirement with `alternatives` is the `or` of them. The
evaluator is checked against every published Language 1 case with a result first
(`check_against_v1`): it must reproduce each one's decision, requirement values, ignored facts and
conflicts, and there must be exactly as many as the corpus holds. The expected values written below
must then equal what it computes, or nothing is written. That is a test of this generator, not a
proof; the Lean model is to replace it, as RFC 0012's does. Refusals rest on the RFC's text, and
`vectors/README.md` lists them.

Keys are named by digest, as the RFC names them: `sha-256:` and the SHA-256 of the key's DER
SubjectPublicKeyInfo. The keys are the published test keys of `test-vectors/evidence-statement/v1`.

Standard library only, deterministic; --check fails if any output differs from what would be written.
These are proposals. They are not part of the conformance corpus.
"""

import base64
import hashlib
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
_spec = importlib.util.spec_from_file_location("rfc0008_generate", HERE.parent / "0008" / "generate.py")
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)

OUT = HERE / "vectors" / "work-contract" / "v2"
V1 = ROOT / "test-vectors" / "work-contract" / "v1"
V1_WITH_A_RESULT = 39  # the published Language 1 cases that have a result; the other 43 are refusals
TEST_KEYS = ROOT / "test-vectors" / "evidence-statement" / "v1" / "keys.json"
FILES = []  # (path relative to OUT, value)
CHECKED = []  # (file label, description)
NOT_CHECKED = []  # (file label, refusal code, description)


# --- Settling, with records that name their signer (step 2) and declared kinds (step 5) -------------


def settle(contract, environment):
    """Step 2 with `signedBy`, step 5 with declared kinds, then RFC 0008's settling of the rest."""
    kinds = contract["kinds"]
    sources = contract["evidence"]["sources"]
    mis_signed, declared, kept = [], [], []
    for fact in environment["facts"]:
        kind = kinds.get(fact["kind"], {})
        named = kind.get("signedBy")
        value = fact["fields"].get(named) if named is not None else None
        if named is not None and not (isinstance(value, str) and value == fact.get("signer")):
            mis_signed.append(fact["id"])
        elif kind.get("assurance") == "declared" and fact["source"] in sources.get(fact["kind"], []):
            declared.append(fact)
        else:
            kept.append(fact)
    records, closed, ignored, conflicts = g.settle(contract, dict(environment, facts=kept))
    for fact in declared:  # each a record of its own, never a conflict; identical facts are one record
        if fact["fields"] not in records[fact["kind"]]:
            records[fact["kind"]].append(fact["fields"])
    order = [f["id"] for f in environment["facts"]]
    ignored = sorted(set(ignored) | set(mis_signed), key=order.index)
    return records, closed, ignored, conflicts


# --- A strong Kleene evaluator of Language 1's predicates (section 7, step 7) ----------------------

T, F, U = "TRUE", "FALSE", "UNKNOWN"


def k_and(values):
    values = list(values)
    if F in values:
        return F
    return U if U in values else T


def k_or(values):
    values = list(values)
    if T in values:
        return T
    return U if U in values else F


def k_not(value):
    return {T: F, F: T, U: U}[value]


def term_value(term, contract, env, binding):
    """(type, value) or None for an absent optional field."""
    if "lit" in term:
        return term["of"], term["lit"]
    if "input" in term:
        return contract["inputs"][term["input"]], env["inputs"][term["input"]]
    if "param" in term:
        p = contract["policy"][term["param"]]
        return p["type"], p["value"]
    kind, fields = binding[term["var"]]
    ty = contract["kinds"][kind]["fields"][term["field"]]
    if term["field"] not in fields:
        return None
    return ty, fields[term["field"]]


def compare(op, ty, a, b):
    if ty["type"] in ("text", "bool"):
        return {"eq": a == b, "ne": a != b}[op]
    a, b = int(a), int(b)
    return {"eq": a == b, "ne": a != b, "lt": a < b, "le": a <= b, "gt": a > b, "ge": a >= b}[op]


def evaluate(pred, contract, env, records, closed, binding):
    if "cmp" in pred:
        left = term_value(pred["left"], contract, env, binding)
        right = term_value(pred["right"], contract, env, binding)
        if left is None or right is None:
            return U
        return T if compare(pred["cmp"], left[0], left[1], right[1]) else F
    if "and" in pred:
        return k_and(evaluate(p, contract, env, records, closed, binding) for p in pred["and"])
    if "or" in pred:
        return k_or(evaluate(p, contract, env, records, closed, binding) for p in pred["or"])
    if "not" in pred:
        return k_not(evaluate(pred["not"], contract, env, records, closed, binding))
    if "exists" in pred or "forall" in pred:
        var = pred.get("exists", pred.get("forall"))
        kind = pred["in"]
        body = pred["where"] if "exists" in pred else pred["holds"]
        values = [
            evaluate(body, contract, env, records, closed, dict(binding, **{var: (kind, fields)}))
            for fields in records.get(kind, [])
        ]
        is_closed = kind in closed
        if "exists" in pred:
            if T in values:
                return T
            return U if (U in values or not is_closed) else F
        if F in values:
            return F
        return U if (U in values or not is_closed) else T
    raise ValueError(f"not a predicate this evaluator reads: {sorted(pred)}")


def requirement_result(requirement, contract, env, records, closed):
    if "alternatives" in requirement:
        alternatives = [
            {"id": a["id"], "value": evaluate(a["predicate"], contract, env, records, closed, {})}
            for a in requirement["alternatives"]
        ]
        return {"alternatives": alternatives, "id": requirement["id"], "value": k_or(a["value"] for a in alternatives)}
    return {"id": requirement["id"], "value": evaluate(requirement["predicate"], contract, env, records, closed, {})}


def compute(contract, env):
    records, closed, ignored, conflicts = settle(contract, env)
    requirements = [requirement_result(r, contract, env, records, closed) for r in contract["requires"]]
    values = [r["value"] for r in requirements]
    decision = "CONTRADICTED" if F in values else "UNDETERMINED" if U in values else "SUPPORTED"
    return {"conflicts": conflicts, "decision": decision, "ignored": ignored, "requirements": requirements}


RESULT = ("conflicts", "decision", "ignored", "requirements")


def check_against_v1():
    """The evaluator must reproduce every published Language 1 case with a result, all of them."""
    reproduced = 0
    for source in sorted((V1 / "cases").glob("*.json")):
        case = json.loads(source.read_text(encoding="utf-8"))
        if "refused" in case["expected"]:
            continue
        got = compute(case["contract"], case["environment"])
        for key in RESULT:
            if got[key] != case["expected"][key]:
                sys.exit(f"the evaluator does not reproduce {key} of test-vectors/work-contract/v1/cases/{source.name}")
        reproduced += 1
    if reproduced != V1_WITH_A_RESULT:
        sys.exit(f"{reproduced} published Language 1 cases with a result were read; the corpus has {V1_WITH_A_RESULT}")
    return reproduced


# --- Cases ------------------------------------------------------------------------------------------

text, time = g.text, g.time
field, cmp = g.field, g.cmp
INT = {"type": "int"}
BOOL = {"type": "bool"}
CUTOFF = g.CUTOFF
BEFORE_CUTOFF = str(int(CUTOFF) - 86400)


def lit(value, ty):
    return {"lit": value, "of": ty}


def key_digest(key_id):
    for entry in json.loads(TEST_KEYS.read_text(encoding="utf-8"))["keys"]:
        if entry["keyId"] == key_id:
            return "sha-256:" + hashlib.sha256(base64.b64decode(entry["publicKey"])).hexdigest()
    raise KeyError(key_id)


# Each person's session key, by the digest of a published test key.
KEY = {"ana": key_digest("test-agent-1"), "eve": key_digest("test-erp-gateway-b"),
       "bob": key_digest("test-erp-gateway-1"), "ana-2": key_digest("test-erp-gateway-revoked")}

SOURCES = {"approval": ["system"], "change": ["system"], "item": ["system"], "label": ["system"],
           "session": ["harness"], "sessionKey": ["registry"]}


def kinds(*names):
    every = {
        "approval": {"fields": {"approver": text(), "change": text(), "id": text()}, "key": ["id"]},
        "change": {"fields": {"author": text(), "id": text()}, "key": ["id"]},
        "item": {"fields": {"change": text(), "class": text(), "id": text()}, "key": ["id"]},
        "label": {"assurance": "declared", "fields": {"agent": text(), "change": text(), "item": text()},
                  "key": ["item", "agent"]},
        "session": {
            "fields": {"configuration": text(), "harness": text(), "item": text(),
                       "model": {"optional": True, "type": "text"}, "operator": text(), "session": text(),
                       "signer": text()},
            "key": ["item", "signer"],
            "signedBy": "signer",
        },
        "sessionKey": {"fields": {"agentExcluded": BOOL, "asOf": time(), "harness": text(), "key": text(),
                                  "operator": text(), "operatorExcluded": BOOL},
                       "key": ["key"]},
    }
    return {n: json.loads(json.dumps(every[n])) for n in names}


def contract(identity, kinds_value, requires):
    value = g.contract(identity, {"change": text()}, kinds_value, requires)
    value["evidence"] = {"conflicts": "unknown", "sources": {k: SOURCES[k] for k in kinds_value}}
    return value


CHANGE = {"input": "change"}
APPROVED = {"exists": "c", "in": "change", "where": {"and": [
    cmp("eq", field("c", "id"), CHANGE),
    {"exists": "a", "in": "approval", "where": {"and": [
        cmp("eq", field("a", "change"), field("c", "id")),
        cmp("ne", field("a", "approver"), field("c", "author")),
    ]}},
]}}


def every_item(body):
    """Every item of the change asked about satisfies the body (items of other changes don't count)."""
    return {"forall": "i", "in": "item", "holds": {"or": [cmp("ne", field("i", "change"), CHANGE), body]}}


ALL_ROUTINE = every_item(cmp("eq", field("i", "class"), lit("routine", text())))
# One session per item that is at once the author's and bound to a key in force for them: the author
# check and the key check read the same session, so two records can't each satisfy half of it.
ALL_ATTESTED_BY_AUTHOR = every_item({"exists": "s", "in": "session", "where": {"and": [
    cmp("eq", field("s", "item"), field("i", "id")),
    {"exists": "c", "in": "change", "where": {"and": [
        cmp("eq", field("c", "id"), CHANGE),
        cmp("eq", field("c", "author"), field("s", "operator")),
    ]}},
    {"exists": "k", "in": "sessionKey", "where": {"and": [
        cmp("eq", field("k", "key"), field("s", "signer")),
        cmp("eq", field("k", "operator"), field("s", "operator")),
        cmp("eq", field("k", "harness"), field("s", "harness")),
        cmp("eq", field("k", "agentExcluded"), lit(True, BOOL)),
        cmp("ge", field("k", "asOf"), {"input": "cutoff"}),
    ]}},
]}})
NO_DECLARED_AGENT = {"forall": "d", "in": "label", "holds": cmp("ne", field("d", "change"), CHANGE)}

ATTESTED_ALTERNATIVES = [
    {"id": "APPROVED", "predicate": APPROVED},
    {"id": "ATTESTED", "predicate": {"and": [ALL_ROUTINE, ALL_ATTESTED_BY_AUTHOR]}},
]
ATTESTED = contract("approval-or-attested", kinds("approval", "change", "item", "session", "sessionKey"),
                    [{"alternatives": ATTESTED_ALTERNATIVES, "id": "APPROVED_OR_ATTESTED"}])

DECLARED_ALTERNATIVES = [
    {"id": "APPROVED", "predicate": APPROVED},
    {"id": "UNDECLARED_ROUTINE", "predicate": {"and": [ALL_ROUTINE, NO_DECLARED_AGENT]}},
]
DECLARED = contract("approval-or-undeclared", kinds("approval", "change", "item", "label"),
                    [{"alternatives": DECLARED_ALTERNATIVES, "id": "APPROVED_OR_UNDECLARED"}])


def fact(index, kind, fields, source=None, signer=None):
    value = {"fields": fields, "id": f"f{index:02d}-{kind}", "kind": kind, "source": source or SOURCES[kind][0]}
    if signer is not None:
        value["signer"] = signer
    return value


def env(facts_value, complete):
    facts_value = sorted(facts_value, key=lambda f: f["id"])
    return {
        "complete": [{"asOf": CUTOFF, "kind": k, "source": SOURCES[k][0]} for k in sorted(complete)],
        "facts": facts_value,
        "inputs": {"change": "CH-1", "cutoff": CUTOFF},
    }


def change(i, author="ana"):
    return fact(i, "change", {"author": author, "id": "CH-1"})


def item(i, id_, klass="routine"):
    return fact(i, "item", {"change": "CH-1", "class": klass, "id": id_})


def approval(i, who):
    return fact(i, "approval", {"approver": who, "change": "CH-1", "id": f"AP-{i}"})


DEFAULT = object()


def session(i, item_id, operator="ana", key="ana", signer=DEFAULT, sid="S-1", harness="harness", model="model-a"):
    """A session record for an item; `key` names the person whose key the record names as its signer,
    and `signer` the person whose key signed the statement (the same unless a case says otherwise)."""
    fields = {"configuration": "sha-256:" + "c" * 64, "harness": harness, "item": item_id, "model": model,
              "operator": operator, "session": sid, "signer": KEY[key]}
    signed_by = KEY[key] if signer is DEFAULT else (None if signer is None else KEY[signer])
    return fact(i, "session", fields, signer=signed_by)


def session_key(i, key="ana", operator="ana", agent_excluded=True, operator_excluded=False, as_of=CUTOFF,
                harness="harness"):
    return fact(i, "sessionKey", {"agentExcluded": agent_excluded, "asOf": as_of, "harness": harness,
                                  "key": KEY[key], "operator": operator, "operatorExcluded": operator_excluded})


def label(i, item_id, change_id="CH-1"):
    return fact(i, "label", {"agent": "agent-x", "change": change_id, "item": item_id})


def expect(values, decision, contract_value, alternatives):
    """The result as the RFC states it, for one requirement with alternatives."""
    requirement = contract_value["requires"][0]
    return {
        "decision": decision,
        "requirements": [{
            "alternatives": [{"id": a["id"], "value": v} for a, v in zip(requirement["alternatives"], alternatives)],
            "id": requirement["id"],
            "value": values,
        }],
    }


def new_case(name, description, contract_value, environment, expected):
    label_ = f"cases/{name}.json"
    if "refused" in expected:
        NOT_CHECKED.append((label_, expected["refused"], description))
    else:
        got = compute(contract_value, environment)
        for key in expected:
            if got[key] != expected[key]:
                sys.exit(f"{label_}: the evaluator gives {key} {got[key]}, the case says {expected[key]}")
        expected = got  # with ignored and conflicts, as settled, where the case doesn't state them
        CHECKED.append((label_, description))
    FILES.append((label_, {"contract": contract_value, "description": description, "environment": environment,
                           "expected": expected}))


ALL = ("approval", "change", "item", "sessionKey")


def build_alternatives():
    c = ATTESTED
    two_items = [change(1), item(2, "I-1"), item(3, "I-2")]
    risky = [change(1), item(2, "I-1"), item(3, "I-2", "risky")]
    sessions = [session(4, "I-1"), session(5, "I-2")]
    key = [session_key(6)]

    def case(name, description, facts_value, values, decision, alternatives, complete=ALL):
        new_case(name, description, c, env(facts_value, complete), expect(values, decision, c, alternatives))

    case("600-approved", "Approved by someone other than the author; no session seen. One alternative is TRUE, so the requirement is.",
         two_items + [approval(7, "ben")] + key, "TRUE", "SUPPORTED", ["TRUE", "UNKNOWN"])
    case("601-attested-without-approval", "No approval, approvals listed complete; every item routine, each made in a session of the author's, signed by a key bound to the author, out of the agent's reach, as of the cutoff. The second alternative holds.",
         two_items + sessions + key, "TRUE", "SUPPORTED", ["FALSE", "TRUE"])
    case("602-neither", "No approval, and an item outside the routine class: both alternatives FALSE.",
         risky + sessions + key, "FALSE", "CONTRADICTED", ["FALSE", "FALSE"])
    case("603-session-missing", "No approval in a complete listing; one item has no session. Sessions are never listed complete, so its existential is UNKNOWN, never FALSE.",
         two_items + [session(4, "I-1")] + key, "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("604-approval-unknown-attested", "Approvals not listed complete, none seen: the first alternative is UNKNOWN. The second is TRUE, so the requirement is TRUE.",
         two_items + sessions + key, "TRUE", "SUPPORTED", ["UNKNOWN", "TRUE"], complete=("change", "item", "sessionKey"))
    case("605-both", "Approved, and attested: both alternatives TRUE.",
         two_items + sessions + key + [approval(7, "ben")], "TRUE", "SUPPORTED", ["TRUE", "TRUE"])
    case("606-approval-unknown-not-routine", "Approvals not listed complete, and an item outside the class: UNKNOWN or FALSE is UNKNOWN.",
         risky + sessions + key, "UNKNOWN", "UNDETERMINED", ["UNKNOWN", "FALSE"], complete=("change", "item", "sessionKey"))
    case("607-author-approves-own", "FALSE and UNKNOWN as in 603, but the first alternative is FALSE through an approval that is there (the author's own), not through none; and no session at all.",
         two_items + [approval(7, "ana")] + key, "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("608-approved-not-routine", "Approved by someone else, and an item outside the class: TRUE or FALSE is TRUE.",
         risky + sessions + key + [approval(7, "ben")], "TRUE", "SUPPORTED", ["TRUE", "FALSE"])
    case("609-approval-unknown-session-missing", "Approvals not listed complete, and an item without a session: UNKNOWN or UNKNOWN.",
         two_items + [session(4, "I-1")] + key, "UNKNOWN", "UNDETERMINED", ["UNKNOWN", "UNKNOWN"],
         complete=("change", "item", "sessionKey"))


def build_signers():
    c = ATTESTED
    base = [change(1), item(2, "I-1"), item(3, "I-2")]

    def case(name, description, facts_value, values, decision, alternatives, **stated):
        expected = dict(expect(values, decision, c, alternatives), **stated)
        new_case(name, description, c, env(facts_value, ALL), expected)

    case("610-signer-field-differs", "The session for I-1 names Ana's key as its signer, but Eve's key signed the statement: the fact is ignored (step 2), so I-1 has no session.",
         base + [session(4, "I-1", signer="eve"), session(5, "I-2"), session_key(6)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"],
         ignored=["f04-session"])
    case("611-no-signer", "A session fact that carries no signer: its kind names its signer, so it is ignored.",
         base + [session(4, "I-1", signer=None), session(5, "I-2"), session_key(6)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"],
         ignored=["f04-session"])
    case("612-operator-not-the-author", "Both items attested, honestly, by Eve's key, bound to Eve, for a change Ana made: the sessions aren't the author's.",
         base + [session(4, "I-1", operator="eve", key="eve"), session(5, "I-2", operator="eve", key="eve"),
                 session_key(6, key="eve", operator="eve")], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("613-claims-another-operator", "Eve's key signs sessions that name Ana as their operator. The binding ties Eve's key to Eve, so no session counts.",
         base + [session(4, "I-1", key="eve"), session(5, "I-2", key="eve"), session_key(6, key="eve", operator="eve")],
         "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("614-agent-not-excluded", "The author's key is bound with agentExcluded false (a file the agent's tools can read); the contract asks for a key out of the agent's reach.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6, agent_excluded=False)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("615-unregistered-key", "Sessions signed by Ana's key, which the binding source doesn't list.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6, key="bob", operator="bob")], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("616-signed-again-differently", "Ana's key signs a second record for I-1 with another session id: one key and one item, different fields, so a conflict, settled as unknown, and neither counts.",
         base + [session(4, "I-1"), session(5, "I-1", sid="S-2"), session(6, "I-2"), session_key(7)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"],
         conflicts=[{"facts": ["f04-session", "f05-session"], "kind": "session"}])
    case("617-other-change-not-read", "A second change's item is outside the class and unattested; only the change asked about is read.",
         base + [fact(4, "item", {"change": "CH-2", "class": "risky", "id": "I-9"}), session(5, "I-1"), session(6, "I-2"), session_key(7)],
         "TRUE", "SUPPORTED", ["FALSE", "TRUE"])
    case("618-another-key-claims-the-item", "Eve's own key, bound to Eve, signs a record claiming I-1 for her session. Records are keyed by item and signer, so it is another record, not a conflict: Ana's records still count.",
         base + [session(4, "I-1"), session(5, "I-2"), session(6, "I-1", operator="eve", key="eve", sid="S-9"),
                 session_key(7), session_key(8, key="eve", operator="eve")], "TRUE", "SUPPORTED", ["FALSE", "TRUE"], conflicts=[])
    case("619-mis-signed-duplicate", "A second record for I-1 names Ana's key with another session id, but Eve's key signed it: it is ignored at step 2, before conflicts, so it conflicts with nothing.",
         base + [session(4, "I-1"), session(5, "I-1", sid="S-2", signer="eve"), session(6, "I-2"), session_key(7)],
         "TRUE", "SUPPORTED", ["FALSE", "TRUE"], ignored=["f05-session"], conflicts=[])


def build_keys():
    c = ATTESTED
    base = [change(1), item(2, "I-1"), item(3, "I-2")]

    def case(name, description, facts_value, values, decision, alternatives, **stated):
        expected = dict(expect(values, decision, c, alternatives), **stated)
        new_case(name, description, c, env(facts_value, ALL), expected)

    case("640-signed-again-the-same", "The harness signed I-1's record twice with the same fields (a retry): one record, not a conflict.",
         base + [session(4, "I-1"), session(5, "I-1"), session(6, "I-2"), session_key(7)], "TRUE", "SUPPORTED", ["FALSE", "TRUE"], conflicts=[])
    case("641-binding-before-the-cutoff", "The only binding of Ana's key is stated as of a day before the cutoff (a key revoked since, or a stale record): no session counts, whatever its records say.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6, as_of=BEFORE_CUTOFF)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("642-binding-for-another-harness", "Ana's key is bound for another harness than the one her sessions name.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6, harness="other-harness")], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("643-operator-excluded-only", "A workload's key the agent can reach: operatorExcluded true, agentExcluded false. The two properties don't compare, and the contract asks for the agent's.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6, agent_excluded=False, operator_excluded=True)],
         "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("644-stale-binding-beside-a-fresh-one", "Two bindings of Ana's key, as of the cutoff and as of a day before: one key, different fields, a conflict, so neither counts. An old binding can't be added to stand in.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6), session_key(7, as_of=BEFORE_CUTOFF)],
         "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"], conflicts=[{"facts": ["f06-sessionKey", "f07-sessionKey"], "kind": "sessionKey"}])
    case("645-signer-on-a-kind-without-signed-by", "An approval fact carries a signer. Its kind has no signedBy, so the signer is never read: decided as 600.",
         base + [fact(7, "approval", {"approver": "ben", "change": "CH-1", "id": "AP-7"}, signer=KEY["bob"]), session_key(6)],
         "TRUE", "SUPPORTED", ["TRUE", "UNKNOWN"], ignored=[])
    case("646-two-keys-of-the-author", "Each item signed by another key of Ana's, both bound to her: each item's session is the author's, so the alternative holds.",
         base + [session(4, "I-1"), session(5, "I-2", key="ana-2"), session_key(6), session_key(7, key="ana-2")],
         "TRUE", "SUPPORTED", ["FALSE", "TRUE"])


def build_declared():
    c = DECLARED
    base = [change(1), item(2, "I-1"), item(3, "I-2")]
    every = ("approval", "change", "item", "label")

    def case(name, description, facts_value, values, decision, alternatives, complete=every, **stated):
        expected = dict(expect(values, decision, c, alternatives), **stated)
        new_case(name, description, c, env(facts_value, complete), expected)

    case("630-nothing-declared", "Routine items, and the change's labels listed complete with none: the second alternative holds.",
         base, "TRUE", "SUPPORTED", ["FALSE", "TRUE"])
    case("631-an-agent-declared", "The same, and the author declared an agent on I-2. A declaration can only take TRUE away: the second alternative is FALSE.",
         base + [label(4, "I-2")], "FALSE", "CONTRADICTED", ["FALSE", "FALSE"])
    case("632-labels-not-listed", "No label seen, but labels aren't listed complete: leaving one out can't be told from there being none, so UNKNOWN.",
         base, "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"], complete=("approval", "change", "item"))
    case("633-approved-despite-declared", "Declared agent work, and approved by someone else: the declaration tightens only the alternative that reads it.",
         base + [label(4, "I-2"), approval(5, "ben")], "TRUE", "SUPPORTED", ["TRUE", "FALSE"])
    case("634-conflicting-declarations", "631's declaration, and a second with the same key (item and agent) that names another change. A declared kind keeps both as records, so they don't conflict, the kind stays closed, and the first still takes TRUE away: CONTRADICTED, as 631, not UNDETERMINED.",
         base + [label(4, "I-2"), label(5, "I-2", change_id="CH-2")], "FALSE", "CONTRADICTED", ["FALSE", "FALSE"], conflicts=[])


def build_limits():
    eight = contract("eight-alternatives", kinds("approval", "change"),
                     [{"alternatives": [{"id": f"A{i}", "predicate": APPROVED} for i in range(1, 9)], "id": "EIGHT"}])
    environment = env([change(1), approval(2, "ben")], ("approval", "change"))
    new_case("660-eight-alternatives", "Eight alternatives, the most there may be: each TRUE, so the requirement is.",
             eight, environment, expect("TRUE", "SUPPORTED", eight, ["TRUE"] * 8))


def refusal(name, description, contract_value, code, environment=None):
    new_case(name, description, contract_value, environment or env([change(1)], ("change",)), {"refused": code})


def build_refusals():
    def with_alternatives(alternatives, kinds_value=None):
        return contract("refusals", kinds_value or kinds("approval", "change", "item"),
                        [{"alternatives": alternatives, "id": "R"}])

    one = with_alternatives([{"id": "APPROVED", "predicate": APPROVED}])
    refusal("620-one-alternative", "A requirement with one alternative: alternatives are two to eight.", one, "CONTRACT_ILL_FORMED")
    both = contract("refusals", kinds("approval", "change", "item"),
                    [{"alternatives": ATTESTED_ALTERNATIVES[:1] + [{"id": "ROUTINE", "predicate": ALL_ROUTINE}],
                      "id": "R", "predicate": APPROVED}])
    refusal("621-predicate-and-alternatives", "A requirement with both a predicate and alternatives is neither form.", both, "CONTRACT_MALFORMED")
    unordered = with_alternatives([{"id": "ROUTINE", "predicate": ALL_ROUTINE}, {"id": "APPROVED", "predicate": APPROVED}])
    refusal("622-alternatives-not-ascending", "Alternatives out of ascending order of id.", unordered, "CONTRACT_ILL_FORMED")
    nine = with_alternatives([{"id": f"A{i}", "predicate": APPROVED} for i in range(1, 10)])
    refusal("623-nine-alternatives", "Nine alternatives: at most eight.", nine, "CONTRACT_ILL_FORMED")
    declared_kinds = kinds("approval", "change", "item", "label")
    exists_declared = with_alternatives(
        [{"id": "APPROVED", "predicate": APPROVED},
         {"id": "DECLARED", "predicate": {"exists": "d", "in": "label", "where": cmp("eq", field("d", "change"), CHANGE)}}],
        declared_kinds)
    refusal("624-exists-over-declared", "An existential over a declared kind: a declaration could then make an alternative TRUE.", exists_declared, "CONTRACT_ILL_FORMED")
    negated = with_alternatives(
        [{"id": "APPROVED", "predicate": APPROVED},
         {"id": "DECLARED", "predicate": {"not": {"forall": "d", "in": "label", "holds": cmp("ne", field("d", "change"), CHANGE)}}}],
        declared_kinds)
    refusal("625-negated-forall-over-declared", "A negated universal over a declared kind is an existential in negation normal form.", negated, "CONTRACT_ILL_FORMED")
    counted = with_alternatives(
        [{"id": "APPROVED", "predicate": APPROVED},
         {"id": "DECLARED", "predicate": {"aggregate": "count", "cmp": "ge", "in": "label", "of": "d",
                                          "than": lit("1", INT), "where": cmp("eq", field("d", "change"), CHANGE)}}],
        declared_kinds)
    refusal("626-count-over-declared", "An aggregate over a declared kind.", counted, "CONTRACT_ILL_FORMED")
    undeclared_field = kinds("approval", "change", "item", "session", "sessionKey")
    undeclared_field["session"]["signedBy"] = "key"
    refusal("627-signed-by-undeclared-field", "signedBy names a field the kind doesn't declare.",
            contract("refusals", undeclared_field, [{"id": "R", "predicate": ALL_ATTESTED_BY_AUTHOR}]), "CONTRACT_ILL_FORMED")
    optional_field = kinds("approval", "change", "item", "session", "sessionKey")
    optional_field["session"]["signedBy"] = "model"
    refusal("628-signed-by-optional-field", "signedBy names an optional field: it must be a text field every record carries.",
            contract("refusals", optional_field, [{"id": "R", "predicate": ALL_ATTESTED_BY_AUTHOR}]), "CONTRACT_ILL_FORMED")
    unknown_assurance = kinds("approval", "change", "item", "label")
    unknown_assurance["label"]["assurance"] = "attested"
    refusal("629-assurance-not-declared", "assurance has one value, declared. A producer's other labels stay outside the contract.",
            contract("refusals", unknown_assurance, [{"id": "R", "predicate": NO_DECLARED_AGENT}]), "CONTRACT_MALFORMED")

    in_body = with_alternatives(
        [{"id": "APPROVED", "predicate": APPROVED},
         {"id": "FEW_UNLABELLED", "predicate": {
             "aggregate": "count", "cmp": "le", "in": "item", "of": "i", "than": lit("0", INT),
             "where": {"forall": "l", "in": "label", "holds": cmp("ne", field("l", "item"), field("i", "id"))}}}],
        declared_kinds)
    refusal("650-declared-in-an-aggregate-body", "A universal over a declared kind inside a count's body: each label makes the body FALSE for one more item, the count drops, and `le 0` can turn TRUE.",
            in_body, "CONTRACT_ILL_FORMED")
    applies = contract("refusals", declared_kinds, [{
        "appliesWhen": NO_DECLARED_AGENT, "id": "R", "predicate": APPROVED}])
    refusal("651-declared-in-applies-when", "With RFC 0012: a universal over a declared kind in appliesWhen. A declaration would make it FALSE and switch the requirement off (NOT_APPLICABLE).",
            applies, "CONTRACT_ILL_FORMED")
    int_field = kinds("approval", "change", "item", "session", "sessionKey")
    int_field["session"]["fields"]["sequence"] = INT
    int_field["session"]["signedBy"] = "sequence"
    refusal("652-signed-by-non-text-field", "signedBy names an int field: it must name a text field.",
            contract("refusals", int_field, [{"id": "R", "predicate": ALL_ROUTINE}]), "CONTRACT_ILL_FORMED")
    signed = contract("refusals", kinds("change", "item", "session", "sessionKey"), [{"id": "R", "predicate": ALL_ATTESTED_BY_AUTHOR}])
    by_name = dict(session(2, "I-1"), signer="session-key-1")
    refusal("653-signer-not-a-key-digest", "A fact whose signer is a key's name, not its digest: not an environment of this form.",
            signed, "ENVIRONMENT_MALFORMED", env([change(1), by_name], ("change",)))
    by_number = dict(session(2, "I-1"), signer=1)
    refusal("654-signer-not-text", "A fact whose signer is a JSON number.",
            signed, "ENVIRONMENT_MALFORMED", env([change(1), by_number], ("change",)))


def readme():
    lines = [
        "# Proposed vectors: alternatives, declared kinds, records that name their signer",
        "",
        "Generated by [`../../../generate.py`](../../../generate.py); do not edit. Proposed by",
        "[RFC 0020](../../../../0020-alternatives-and-attested-sessions.md); not part of the conformance corpus. They",
        "add to RFC 0008's vectors, which this RFC leaves unchanged.",
        "",
        "- `cases/600`–`609`: a requirement with an approval and an attested alternative, each of the nine",
        "  combinations of their values, with 603 and 607 both `FALSE` and `UNKNOWN` (the approval absent, and",
        "  the author's own).",
        "- `cases/610`–`619`: session records that name their signer, and the binding of keys to operators.",
        "- `cases/620`–`629` and `650`–`654`: refusals.",
        "- `cases/630`–`634`: a declared kind, which can only take TRUE away.",
        "- `cases/640`–`646`: re-signing, the binding as of the cutoff, custody's two properties.",
        "- `cases/660`: eight alternatives, the most there may be.",
        "",
        "Keys are named by digest (`sha-256:` and the SHA-256 of the key's DER SubjectPublicKeyInfo); they are",
        "the published test keys of `test-vectors/evidence-statement/v1/keys.json`. Items are named `I-1`, `I-2`",
        "to be read easily; `session-attestation-1` asks for names that mean one item everywhere, which the",
        "language doesn't check.",
        "",
        f"**Checked by the generator, not yet by a model.** {len(CHECKED)} cases have a result. The generator",
        f"computes each with its own evaluator, which first reproduces all {V1_WITH_A_RESULT} published Language 1",
        "cases with a result (their decision, requirement values, ignored facts and conflicts), and refuses",
        "to write a case whose stated values differ. A Lean model of RFC 0020 is to replace this check, as",
        "RFC 0012's does (the RFC's Formal semantics).",
        "",
        f"**Not checked.** {len(NOT_CHECKED)} cases are refusals. They rest on the RFC's text:",
        "",
        "| Case | Refusal | Why |",
        "| --- | --- | --- |",
    ]
    lines += [f"| `{label_}` | `{code}` | {description} |" for label_, code, description in NOT_CHECKED]
    return "\n".join(lines) + "\n"


def main():
    check = "--check" in sys.argv[1:]
    reproduced = check_against_v1()
    build_alternatives()
    build_signers()
    build_refusals()
    build_declared()
    build_keys()
    build_limits()
    outputs = {OUT / path: json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n" for path, value in FILES}
    outputs[OUT / "README.md"] = readme()
    stale = []
    for path, content in sorted(outputs.items()):
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != content:
            stale.append(path)
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
    extra = sorted(set((OUT / "cases").glob("*.json")) - set(outputs))
    if extra:
        stale += extra
        if not check:
            for path in extra:
                path.unlink()
    if check and stale:
        sys.exit("out of date: " + ", ".join(str(p.relative_to(ROOT)) for p in stale))
    print(f"{len(FILES)} cases ({len(CHECKED)} with a result, {len(NOT_CHECKED)} refusals); "
          f"the evaluator reproduced all {reproduced} published Language 1 cases with a result")


if __name__ == "__main__":
    main()
