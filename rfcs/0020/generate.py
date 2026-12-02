#!/usr/bin/env python3
"""Writes the vectors proposed by RFC 0020 (alternatives, declared kinds, records that name their signer).

    python3 rfcs/0020/generate.py [--check]

Built on RFC 0008's generator (`rfcs/0008/generate.py`), which it imports for the shape of a case
and the helpers that write contracts. One output:

* `rfcs/0020/vectors/work-contract/v2/cases/6*`: the cases RFC 0020's Vectors section lists.

**What checks the expectations.** There is no Lean model of RFC 0020 yet (its Formal semantics says
what it needs). Until there is, every expectation with a result is computed here by a small
evaluator of Language 1's predicates under strong Kleene logic (section 7 of its specification),
with this RFC's two additions: a fact of a kind with `signedBy` is ignored unless the named field is
its `signer` (step 2), and a requirement with `alternatives` is the `or` of them. The evaluator is
checked against every published Language 1 case first (`check_against_v1`): it must reproduce each
one's requirement values and decision. The expected values written below must then equal what it
computes, or nothing is written. That is a test of this generator, not a proof; the Lean model is to
replace it, as RFC 0012's does. Refusals rest on the RFC's text, and `vectors/README.md` lists them.

Standard library only, deterministic; --check fails if any output differs from what would be written.
These are proposals. They are not part of the conformance corpus.
"""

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
FILES = []  # (path relative to OUT, value)
CHECKED = []  # (file label, description)
NOT_CHECKED = []  # (file label, refusal code, description)


# --- Settling, with records that name their signer (step 2) ----------------------------------------


def settle(contract, environment):
    """Step 2 with `signedBy`, then RFC 0008's settling of what is left."""
    kinds = contract["kinds"]
    mis_signed = []
    kept = []
    for fact in environment["facts"]:
        named = kinds.get(fact["kind"], {}).get("signedBy")
        if named is not None and fact["fields"].get(named) != fact.get("signer"):
            mis_signed.append(fact["id"])
        else:
            kept.append(fact)
    records, closed, ignored, conflicts = g.settle(contract, dict(environment, facts=kept))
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


def check_against_v1():
    """The evaluator must reproduce every published Language 1 case it can read."""
    reproduced = 0
    for source in sorted((V1 / "cases").glob("*.json")):
        case = json.loads(source.read_text(encoding="utf-8"))
        if "refused" in case["expected"]:
            continue
        got = compute(case["contract"], case["environment"])
        expected = case["expected"]
        if got["decision"] != expected["decision"] or got["requirements"] != expected["requirements"]:
            sys.exit(f"the evaluator does not reproduce test-vectors/work-contract/v1/cases/{source.name}")
        reproduced += 1
    if reproduced < 20:
        sys.exit(f"only {reproduced} published cases were read; expected the corpus")
    return reproduced


# --- Cases ------------------------------------------------------------------------------------------

text, time = g.text, g.time
field, cmp = g.field, g.cmp
INT = {"type": "int"}
CUTOFF = g.CUTOFF


def lit(value, ty):
    return {"lit": value, "of": ty}


SOURCES = {"approval": ["system"], "change": ["system"], "item": ["system"], "label": ["system"],
           "session": ["harness"], "sessionKey": ["registry"]}


def kinds(*names, signed=True, declared=True):
    every = {
        "approval": {"fields": {"approver": text(), "change": text(), "id": text()}, "key": ["id"]},
        "change": {"fields": {"author": text(), "id": text()}, "key": ["id"]},
        "item": {"fields": {"change": text(), "class": text(), "id": text()}, "key": ["id"]},
        "label": {"assurance": "declared", "fields": {"agent": text(), "change": text(), "item": text()},
                  "key": ["item", "agent"]},
        "session": {
            "fields": {"at": time(), "configuration": text(), "harness": text(), "item": text(),
                       "model": {"optional": True, "type": "text"}, "operator": text(), "session": text(),
                       "signer": text()},
            "key": ["item"],
            "signedBy": "signer",
        },
        "sessionKey": {"fields": {"custody": INT, "harness": text(), "key": text(), "operator": text()},
                       "key": ["key"]},
    }
    out = {n: json.loads(json.dumps(every[n])) for n in names}
    if not signed and "session" in out:
        del out["session"]["signedBy"]
    if not declared and "label" in out:
        del out["label"]["assurance"]
    return out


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
ALL_SIGNED = every_item({"exists": "s", "in": "session", "where": {"and": [
    cmp("eq", field("s", "item"), field("i", "id")),
    {"exists": "k", "in": "sessionKey", "where": {"and": [
        cmp("eq", field("k", "key"), field("s", "signer")),
        cmp("eq", field("k", "operator"), field("s", "operator")),
        cmp("ge", field("k", "custody"), lit("1", INT)),
    ]}},
]}})
ALL_BY_AUTHOR = every_item({"exists": "s", "in": "session", "where": {"and": [
    cmp("eq", field("s", "item"), field("i", "id")),
    {"exists": "c", "in": "change", "where": {"and": [
        cmp("eq", field("c", "id"), CHANGE),
        cmp("eq", field("c", "author"), field("s", "operator")),
    ]}},
]}})
NO_DECLARED_AGENT = {"forall": "d", "in": "label", "holds": cmp("ne", field("d", "change"), CHANGE)}

ATTESTED_ALTERNATIVES = [
    {"id": "APPROVED", "predicate": APPROVED},
    {"id": "ATTESTED", "predicate": {"and": [ALL_ROUTINE, ALL_SIGNED, ALL_BY_AUTHOR]}},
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


def session(i, item_id, operator="ana", key="k-ana", signer="k-ana", sid="S-1"):
    fields = {"at": "1766000000", "configuration": "sha-256:" + "c" * 64, "harness": "harness/1.0", "item": item_id,
              "model": "model-a", "operator": operator, "session": sid, "signer": key}
    return fact(i, "session", fields, signer=signer)


def session_key(i, key="k-ana", operator="ana", custody="1"):
    return fact(i, "sessionKey", {"custody": custody, "harness": "harness", "key": key, "operator": operator})


def label(i, item_id):
    return fact(i, "label", {"agent": "agent-x", "change": "CH-1", "item": item_id})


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
        for key in ("decision", "requirements"):
            if got[key] != expected[key]:
                sys.exit(f"{label_}: the evaluator gives {key} {got[key]}, the case says {expected[key]}")
        expected = got  # with ignored and conflicts, as settled
        CHECKED.append((label_, description))
    FILES.append((label_, {"contract": contract_value, "description": description, "environment": environment,
                           "expected": expected}))


ALL = ("approval", "change", "item", "sessionKey")


def build_alternatives():
    c = ATTESTED
    two_items = [change(1), item(2, "I-1"), item(3, "I-2")]
    sessions = [session(4, "I-1"), session(5, "I-2", sid="S-1")]
    key = [session_key(6)]

    def case(name, description, facts_value, values, decision, alternatives, complete=ALL):
        new_case(name, description, c, env(facts_value, complete), expect(values, decision, c, alternatives))

    case("600-approved", "Approved by someone other than the author; no session seen. One alternative is TRUE, so the requirement is.",
         two_items + [approval(7, "ben")] + key, "TRUE", "SUPPORTED", ["TRUE", "UNKNOWN"])
    case("601-attested-without-approval", "No approval, approvals listed complete; every item routine, each made in a session signed by a key registered for the author. The second alternative holds.",
         two_items + sessions + key, "TRUE", "SUPPORTED", ["FALSE", "TRUE"])
    case("602-neither", "No approval, and an item outside the routine class: both alternatives FALSE.",
         [change(1), item(2, "I-1"), item(3, "I-2", "risky")] + sessions + key, "FALSE", "CONTRADICTED", ["FALSE", "FALSE"])
    case("603-session-missing", "No approval; one item has no session. Sessions are never listed complete, so its existential is UNKNOWN, never FALSE.",
         two_items + [session(4, "I-1")] + key, "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("604-approval-unknown-attested", "Approvals not listed complete, none seen: the first alternative is UNKNOWN. The second is TRUE, so the requirement is TRUE.",
         two_items + sessions + key, "TRUE", "SUPPORTED", ["UNKNOWN", "TRUE"], complete=("change", "item", "sessionKey"))
    case("605-both", "Approved, and attested: both alternatives TRUE.",
         two_items + sessions + key + [approval(7, "ben")], "TRUE", "SUPPORTED", ["TRUE", "TRUE"])
    case("606-approval-unknown-not-routine", "Approvals not listed complete, and an item outside the class: UNKNOWN or FALSE is UNKNOWN.",
         [change(1), item(2, "I-1"), item(3, "I-2", "risky")] + sessions + key, "UNKNOWN", "UNDETERMINED", ["UNKNOWN", "FALSE"],
         complete=("change", "item", "sessionKey"))
    case("607-author-approves-own", "The only approval is the author's own; no session: FALSE or UNKNOWN.",
         two_items + [approval(7, "ana")] + key, "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])


def build_signers():
    c = ATTESTED
    base = [change(1), item(2, "I-1"), item(3, "I-2")]

    def case(name, description, facts_value, values, decision, alternatives):
        new_case(name, description, c, env(facts_value, ALL), expect(values, decision, c, alternatives))

    case("610-signer-field-differs", "The session for I-1 names k-ana as its signer, but the statement was signed by k-eve: the fact is ignored (step 2), so I-1 has no session.",
         base + [session(4, "I-1", signer="k-eve"), session(5, "I-2"), session_key(6)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("611-no-signer", "A session fact that carries no signer: its kind names its signer, so it is ignored.",
         base + [session(4, "I-1", signer=None), session(5, "I-2"), session_key(6)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("612-operator-not-the-author", "Both items attested, honestly, by Eve's registered key, for a change Ana made: the sessions aren't the author's.",
         base + [session(4, "I-1", operator="eve", key="k-eve", signer="k-eve"), session(5, "I-2", operator="eve", key="k-eve", signer="k-eve"),
                 session_key(6, key="k-eve", operator="eve")], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("613-claims-another-operator", "Eve's key signs sessions that claim Ana as operator. The registry ties k-eve to Eve, so no session counts.",
         base + [session(4, "I-1", key="k-eve", signer="k-eve"), session(5, "I-2", key="k-eve", signer="k-eve"),
                 session_key(6, key="k-eve", operator="eve")], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("614-custody-too-low", "The author's key is registered with custody 0 (a file the agent can read); the contract asks for at least 1.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6, custody="0")], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("615-unregistered-key", "Sessions signed by k-ana, which the registry's complete listing doesn't hold.",
         base + [session(4, "I-1"), session(5, "I-2"), session_key(6, key="k-bob", operator="bob")], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("616-two-sessions-one-item", "Two validly signed sessions claim I-1 with different fields: a conflict, settled as unknown, so neither counts.",
         base + [session(4, "I-1"), session(5, "I-1", sid="S-2"), session(6, "I-2"), session_key(7)], "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"])
    case("617-other-change-not-read", "A second change's item is outside the class and unattested; only the change asked about is read.",
         base + [fact(4, "item", {"change": "CH-2", "class": "risky", "id": "I-9"}), session(5, "I-1"), session(6, "I-2"), session_key(7)],
         "TRUE", "SUPPORTED", ["FALSE", "TRUE"])


def build_declared():
    c = DECLARED
    base = [change(1), item(2, "I-1"), item(3, "I-2")]
    every = ("approval", "change", "item", "label")

    def case(name, description, facts_value, values, decision, alternatives, complete=every):
        new_case(name, description, c, env(facts_value, complete), expect(values, decision, c, alternatives))

    case("630-nothing-declared", "Routine items, and the change's labels listed complete with none: the second alternative holds.",
         base, "TRUE", "SUPPORTED", ["FALSE", "TRUE"])
    case("631-an-agent-declared", "The same, and the author declared an agent on I-2. A declaration can only take TRUE away: the second alternative is FALSE.",
         base + [label(4, "I-2")], "FALSE", "CONTRADICTED", ["FALSE", "FALSE"])
    case("632-labels-not-listed", "No label seen, but labels aren't listed complete: leaving one out can't be told from there being none, so UNKNOWN.",
         base, "UNKNOWN", "UNDETERMINED", ["FALSE", "UNKNOWN"], complete=("approval", "change", "item"))
    case("633-approved-despite-declared", "Declared agent work, and approved by someone else: the declaration tightens only the alternative that reads it.",
         base + [label(4, "I-2"), approval(5, "ben")], "TRUE", "SUPPORTED", ["TRUE", "FALSE"])


def refusal(name, description, contract_value, code):
    environment = env([change(1)], ("change",))
    new_case(name, description, contract_value, environment, {"refused": code})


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
            contract("refusals", undeclared_field, [{"id": "R", "predicate": ALL_SIGNED}]), "CONTRACT_ILL_FORMED")
    optional_field = kinds("approval", "change", "item", "session", "sessionKey")
    optional_field["session"]["signedBy"] = "model"
    refusal("628-signed-by-optional-field", "signedBy names an optional field: it must be a text field every record carries.",
            contract("refusals", optional_field, [{"id": "R", "predicate": ALL_SIGNED}]), "CONTRACT_ILL_FORMED")
    unknown_assurance = kinds("approval", "change", "item", "label")
    unknown_assurance["label"]["assurance"] = "attested"
    refusal("629-assurance-not-declared", "assurance has one value, declared.",
            contract("refusals", unknown_assurance, [{"id": "R", "predicate": NO_DECLARED_AGENT}]), "CONTRACT_MALFORMED")


def readme():
    lines = [
        "# Proposed vectors: alternatives, declared kinds, records that name their signer",
        "",
        "Generated by [`../../../generate.py`](../../../generate.py); do not edit. Proposed by",
        "[RFC 0020](../../../../0020-alternatives-and-attested-sessions.md); not part of the conformance corpus. They",
        "add to RFC 0008's vectors, which this RFC leaves unchanged.",
        "",
        "- `cases/60x`: a requirement with two alternatives, and each combination of their values.",
        "- `cases/61x`: session records that name their signer, and the registry's binding of keys to operators.",
        "- `cases/62x`: refusals.",
        "- `cases/63x`: a declared kind, which can only take TRUE away.",
        "",
        f"**Checked by the generator, not yet by a model.** {len(CHECKED)} cases have a result. The generator",
        "computes each with its own evaluator, which first reproduces every published Language 1 case,",
        "and refuses to write a case whose stated values differ. A Lean model of RFC 0020 is to replace",
        "this check, as RFC 0012's does (the RFC's Formal semantics).",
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
    if check and stale:
        sys.exit("out of date: " + ", ".join(str(p.relative_to(ROOT)) for p in stale))
    print(f"{len(FILES)} cases ({len(CHECKED)} with a result, {len(NOT_CHECKED)} refusals); "
          f"the evaluator reproduced {reproduced} published Language 1 cases")


if __name__ == "__main__":
    main()
