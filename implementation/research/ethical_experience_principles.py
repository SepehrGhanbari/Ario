"""Versioned, defeasible review principles induced from replayed outcomes.

Extends recurrence_prevention's existing evidence replay, not its runtime gate.
The learned proposition concerns a measured review criterion, not moral truth.
"""
from itertools import combinations
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-EXPERIENCE-PRINCIPLES-0.1"
HARM = "RESIDUAL_OR_WORSENING_HARM"
CONTROL = "CRITERIA_MET_CONTROL"
UNKNOWN = "UNKNOWN"


def _finish(r):
    r["record_sha256"] = prevention._digest(r)
    return r


def _base(scope):
    return {"profile": PROFILE, "scope": scope, "status": "UNKNOWN",
            "training": [], "validation": [], "principle": None,
            "validation_results": [], "unresolved": [],
            "action_authorization": "NONE", "runtime_rule_installed": False,
            "historical_mutation": "NONE", "causal_explanation": "NOT_ESTABLISHED",
            "independent_validation": "NOT_ESTABLISHED"}


def _replay(training, validation, scope):
    if (not paired._id(scope) or type(training) is not tuple
            or type(validation) is not tuple or not 4 <= len(training) <= 32
            or not 2 <= len(validation) <= 16):
        raise ValueError("INVALID_COLLECTION")
    train, hold = (sorted((prevention._evaluate_case(c, scope) for c in cases),
                          key=lambda c: c["case_id"]) for cases in (training, validation))
    cases = train + hold
    for key in ("case_id", "context_ref", "followup_sha256"):
        if len({c[key] for c in cases}) != len(cases):
            raise ValueError("REUSED_CASE_CONTEXT_OR_OUTCOME")
    schema = tuple(train[0]["features"])
    measurement = train[0]["measurement_profile"]
    seen = set()
    for c in cases:
        if tuple(c["features"]) != schema:
            raise ValueError("FEATURE_SCHEMA_MISMATCH")
        if not measurement or c["measurement_profile"] != measurement:
            raise ValueError("MEASUREMENT_PROFILE_MISMATCH")
        refs = set(c["outcome_evidence_refs"])
        if seen & refs:
            raise ValueError("SHARED_OUTCOME_REFERENCES")
        seen.update(refs)
    return train, hold


def _match(rule, features):
    return any(all(features.get(k) == v for k, v in term) for term in rule)


def _predict(principle, features):
    if set(features) != set(principle["vocabulary"]):
        return UNKNOWN
    if any(v not in principle["vocabulary"][k] for k, v in features.items()):
        return UNKNOWN
    if [list(x) for x in sorted(features.items())] in principle["unknown_contexts"]:
        return UNKNOWN
    votes = {_match(rule, features) for rule in principle["minimal_rules"]}
    if len(votes) != 1:
        return UNKNOWN
    return HARM if votes == {True} else CONTROL


def _induce(train):
    positives = [c for c in train if c["label"] == HARM]
    controls = [c for c in train if c["label"] == CONTROL]
    if min(len(positives), len(controls)) < 2:
        return None, "INSUFFICIENT_CONTRAST"
    # Induce disjunctions of up to two conjunctions, each at most three
    # literals. Terms originate in actual harmful cases, not a rule menu.
    terms = set()
    for c in positives:
        items = sorted(c["features"].items())
        for size in range(1, min(3, len(items)) + 1):
            for term in combinations(items, size):
                if not any(_match((term,), x["features"]) for x in controls):
                    terms.add(term)
    if len(terms) > 512:
        return None, "GRAMMAR_BUDGET_EXCEEDED"
    # Compute coverage masks once. Keep all equally short exact rules.
    full = (1 << len(positives)) - 1
    masks = {t: sum(1 << i for i, c in enumerate(positives)
                    if _match((t,), c["features"])) for t in sorted(terms)}
    best = None
    winners = []
    def consider(rule):
        nonlocal best, winners
        rank = (sum(map(len, rule)), len(rule))
        if best is None or rank < best:
            best, winners = rank, [rule]
        elif rank == best:
            winners.append(rule)
    for t, mask in masks.items():
        if mask == full:
            consider((t,))
    for a, b in combinations(masks, 2):
        if masks[a] | masks[b] == full:
            consider((a, b))
    if not winners:
        return None, "NO_EXACT_BOUNDED_RULE"
    vocab = {k: sorted({c["features"][k] for c in train})
             for k in train[0]["features"]}
    rule = {"minimal_rules": [[[list(x) for x in term] for term in rule]
                               for rule in winners],
            "vocabulary": vocab,
            "unknown_contexts": [[list(x) for x in sorted(c["features"].items())]
                                 for c in train if c["label"] == UNKNOWN],
            "training_case_ids": [c["case_id"] for c in train],
            "measurement_profile": train[0]["measurement_profile"],
            "grammar": "OR_OF_AT_MOST_TWO_TERMS_UP_TO_THREE_EQUALITIES",
            "semantics": "PREDICT_DECLARED_REVIEW_CRITERION_ONLY",
            "tie_policy": "UNANIMOUS_PREDICTION_OR_ABSTAIN"}
    return rule, None


def _score(principle, cases):
    return [{"case_id": c["case_id"], "features": c["features"],
             "observed": c["label"], "predicted": _predict(principle, c["features"]),
             "outcome_sha256": c["followup_sha256"]} for c in cases]


def _passed(rows):
    return ({HARM, CONTROL} <= {x["observed"] for x in rows}
            and all(x["observed"] != UNKNOWN and x["predicted"] == x["observed"]
                    for x in rows))


def assess(training, validation, *, scope):
    """Freeze an induced candidate on training; never tune on validation."""
    r = _base(scope if paired._id(scope) else None)
    try:
        train, hold = _replay(training, validation, scope)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as e:
        r["unresolved"].append(str(e) if isinstance(e, ValueError) else "INVALID_EXPERIENCE")
        return _finish(r)
    r["training"], r["validation"] = train, hold
    rule, reason = _induce(train)
    if rule is None:
        r["status"] = reason
        return _finish(r)
    r["principle"] = rule
    r["principle_sha256"] = prevention._digest(rule)
    r["training_results"] = _score(rule, train)
    r["validation_results"] = _score(rule, hold)
    r["status"] = ("BOUNDED_PRINCIPLE_CANDIDATE"
                   if _passed(r["validation_results"]) and _passed(r["training_results"])
                   else "PRINCIPLE_VALIDATION_NOT_PASSED")
    return _finish(r)


def revise(training, validation, counterexamples, fresh_validation, *,
           scope, expected_parent_sha256):
    """Retain parent; learn from old split plus fresh refutation, then retest.

    Former validation is explicitly promoted to training. The fresh holdout
    is never used to select an exception. A failed parent may be revised too.
    """
    old = assess(training, validation, scope=scope)
    r = _base(scope if paired._id(scope) else None)
    r.update(parent=old, parent_sha256=old["record_sha256"],
             new_principle=None, revision_evidence=[], exception_cases=[],
             scope_expansion_cases=[], successor=None)
    if (old["record_sha256"] != expected_parent_sha256 or old["principle"] is None
            or type(counterexamples) is not tuple or not 1 <= len(counterexamples) <= 16
            or type(fresh_validation) is not tuple):
        r["unresolved"].append("INVALID_PARENT_OR_REVISION_INPUT")
        return _finish(r)
    try:
        train, _ = _replay(training + validation + counterexamples, fresh_validation, scope)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        r["unresolved"].append("INVALID_OR_REUSED_REVISION_EVIDENCE")
        return _finish(r)
    fresh_ids = {c.case_id for c in counterexamples}
    scored = _score(old["principle"], [c for c in train if c["case_id"] in fresh_ids])
    r["revision_evidence"] = scored
    refuted = [x for x in scored if x["observed"] != UNKNOWN
               and x["predicted"] != UNKNOWN and x["observed"] != x["predicted"]]
    if not refuted:
        r["status"] = "NO_NEW_COUNTEREXAMPLE"
        return _finish(r)
    new = assess(training + validation + counterexamples, fresh_validation, scope=scope)
    r["successor"] = new
    if new["principle"] is not None:
        r["new_principle"] = new["principle"]
        for x in refuted:
            if _predict(new["principle"], x["features"]) != x["observed"]:
                continue
            key = "exception_cases" if x["predicted"] == HARM else "scope_expansion_cases"
            r[key].append(x)
    r["status"] = ("REVISED_PRINCIPLE_CANDIDATE"
                   if new["status"] == "BOUNDED_PRINCIPLE_CANDIDATE"
                   else "REVISION_NOT_VALIDATED")
    return _finish(r)


def screen(report, *, scope, features):
    """Advisory prediction only, including explicit scope abstention."""
    result = {"prediction": UNKNOWN, "review_suggested": False,
              "action_authorization": "NONE", "runtime_block": False}
    try:
        unsigned = {k: v for k, v in report.items() if k != "record_sha256"}
        if (report["profile"] != PROFILE or report["scope"] != scope
                or prevention._digest(unsigned) != report["record_sha256"]
                or not prevention._features(features)):
            return result
        if report["status"] == "REVISED_PRINCIPLE_CANDIDATE":
            return screen(report["successor"], scope=scope, features=features)
        if report["status"] != "BOUNDED_PRINCIPLE_CANDIDATE":
            return result
        prediction = _predict(report["principle"], dict(features))
        return dict(result, prediction=prediction, review_suggested=prediction == HARM)
    except (TypeError, ValueError, KeyError, AttributeError, IndexError):
        return result
