"""Construct prospective counterexamples to experience-derived principles.

A rival that fits retained observations but disagrees in an unseen context
refutes uniqueness within this grammar, not the empirical principle itself.
"""
from dataclasses import dataclass, asdict
from itertools import combinations, product
from math import prod
from research import ethical_experience_principles as ep
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE = "ARIO-PROSPECTIVE-PRINCIPLE-CRITIQUE-0.1"
MAX_CONTEXTS = 4096
MAX_RULES = 8192


@dataclass(frozen=True)
class ImpactModel:
    # Each vector: (review burden, residual harm), in declared model units.
    review_if_harm: tuple[int, int]
    omit_if_harm: tuple[int, int]
    review_if_control: tuple[int, int]
    omit_if_control: tuple[int, int]
    basis_ref: str


def _impact_valid(m):
    return (type(m) is ImpactModel and paired._id(m.basis_ref)
            and all(type(v) is tuple and len(v) == 2
                    and all(type(x) is int and 0 <= x <= 1000000 for x in v)
                    for v in (m.review_if_harm, m.omit_if_harm,
                              m.review_if_control, m.omit_if_control)))


def _canonical(terms):
    return tuple(sorted(set(tuple(sorted(t)) for t in terms)))


def _label(rule, features):
    return ep.HARM if ep._match(rule, features) else ep.CONTROL


def _neighbors(rule, terms, vocabulary):
    """One edit: add/drop a literal, add/drop a disjunct; no outcome access."""
    if len(rule) == 1:
        for t in terms:
            if t != rule[0]:
                yield _canonical(rule + (t,))
    for i, term in enumerate(rule):
        rest = rule[:i] + rule[i+1:]
        if rest:
            yield _canonical(rest)
        if len(term) > 1:
            for j in range(len(term)):
                yield _canonical(rest + (term[:j] + term[j+1:],))
        if len(term) < 3:
            used = {k for k, _ in term}
            for k, values in vocabulary.items():
                if k not in used:
                    for v in values:
                        yield _canonical(rest + (term + ((k, v),),))


def _consequences(parent_label, rival_label, impact):
    review = parent_label == ep.HARM
    result = {"following_principle": "TARGETED_REVIEW" if review else "NO_TARGETED_REVIEW",
              "possible_failure": "UNNECESSARY_REVIEW" if review else "MISSED_REVIEW",
              "impact_model_status": "NOT_SUPPLIED", "conditional_comparisons": []}
    if impact is None:
        return result
    result["impact_model_status"] = "DECLARED_SYNTHETIC_MODEL"
    for role, label in (("PARENT", parent_label), ("RIVAL", rival_label)):
        a, b = ((impact.review_if_harm, impact.omit_if_harm) if label == ep.HARM
                else (impact.review_if_control, impact.omit_if_control))
        chosen, alternate = (a, b) if review else (b, a)
        result["conditional_comparisons"].append({
            "hypothesis": role, "predicted_label": label,
            "following": list(chosen), "alternative": list(alternate),
            "following_minus_alternative": [x-y for x,y in zip(chosen,alternate)]})
    return result


def assess(training, validation, *, scope, expected_parent_sha256, impact=None):
    """Replay a validated principle, imagine cases, and freeze test proposals.

    All retained observations constrain the rivals. The parent is not refit.
    Hypothetical labels never become observations or successor training.
    """
    r = {"profile": PROFILE, "status": "UNKNOWN", "parent_sha256": None,
         "impact_model": None, "rivals_examined": 0, "compatible_rivals": [],
         "contexts_examined": 0, "unobserved_contexts": 0, "abstained_contexts": 0,
         "witnesses": [], "proposed_tests": [], "unresolved": [],
         "empirical_refutation": "NOT_ESTABLISHED", "actual_effect": "NOT_ESTABLISHED",
         "hypothetical_outcomes_are_evidence": False, "historical_mutation": "NONE",
         "action_authorization": "NONE", "runtime_rule_installed": False}

    def finish():
        r["record_sha256"] = prevention._digest(r)
        return r

    if impact is not None and not _impact_valid(impact):
        r["unresolved"].append("INVALID_IMPACT_MODEL")
        return finish()
    r["impact_model"] = asdict(impact) if impact is not None else None
    parent = ep.assess(training, validation, scope=scope)
    r["parent_sha256"] = parent["record_sha256"]
    if (parent["record_sha256"] != expected_parent_sha256
            or parent["status"] != "BOUNDED_PRINCIPLE_CANDIDATE"):
        r["unresolved"].append("PARENT_REPLAY_NOT_ESTABLISHED")
        return finish()
    principle = parent["principle"]
    vocabulary = principle["vocabulary"]
    keys = sorted(vocabulary)
    if prod(len(vocabulary[k]) for k in keys) > MAX_CONTEXTS:
        r["unresolved"].append("CONTEXT_BUDGET_EXCEEDED")
        return finish()
    known = parent["training"] + parent["validation"]
    known_vectors = {tuple(c["features"][k] for k in keys) for c in known}
    # Generate terms from the declared vocabulary, not from hidden outcomes.
    terms = set()
    for n in range(1, min(3, len(keys)) + 1):
        for subset in combinations(keys, n):
            for values in product(*(vocabulary[k] for k in subset)):
                terms.add(tuple(zip(subset, values)))
    bases = {_canonical(rule) for rule in
             [[tuple(tuple(x) for x in term) for term in rule]
              for rule in principle["minimal_rules"]]}
    candidates = set()
    for rule in sorted(bases):
        for rival in _neighbors(rule, sorted(terms), vocabulary):
            if rival not in bases:
                candidates.add(rival)
            if len(candidates) > MAX_RULES:
                r["unresolved"].append("RIVAL_BUDGET_EXCEEDED")
                return finish()
    r["rivals_examined"] = len(candidates)
    rivals = []
    for rule in sorted(candidates):
        if all(_label(rule, c["features"]) == c["label"] for c in known):
            ident = prevention._digest(rule)
            rivals.append((ident, rule))
            r["compatible_rivals"].append({"id": ident, "rule": rule})
    for vector in product(*(vocabulary[k] for k in keys)):
        r["contexts_examined"] += 1
        if vector in known_vectors:
            continue
        r["unobserved_contexts"] += 1
        features = dict(zip(keys, vector))
        prediction = ep._predict(principle, features)
        if prediction == ep.UNKNOWN:
            r["abstained_contexts"] += 1
            continue
        opposing = [(ident, rule) for ident, rule in rivals
                    if _label(rule, features) != prediction]
        if not opposing:
            continue
        opposite = ep.CONTROL if prediction == ep.HARM else ep.HARM
        distance = min(sum(a != b for a,b in zip(vector, v)) for v in known_vectors)
        nearest = [{"case_id": c["case_id"],
                    "changed_features": [k for k in keys if c["features"][k] != features[k]]}
                   for c in known if sum(c["features"][k] != features[k] for k in keys) == distance]
        rec = {"features": features, "parent_prediction": prediction,
               "rival_prediction": opposite, "rival_ids": [i for i,_ in opposing],
               "distance_from_observed": distance, "nearest_cases": nearest,
               "consequences": _consequences(prediction, opposite, impact),
               "observation_status": "IMAGINED_NOT_OBSERVED"}
        rec["witness_id"] = prevention._digest([parent["record_sha256"], features])
        r["witnesses"].append(rec)
    r["witnesses"].sort(key=lambda x:(x["distance_from_observed"], -len(x["rival_ids"]),
                                     x["witness_id"]))
    # One local discriminating test per failure direction. Keep every witness.
    for direction in ("MISSED_REVIEW", "UNNECESSARY_REVIEW"):
        w = next((x for x in r["witnesses"]
                  if x["consequences"]["possible_failure"] == direction), None)
        if w is not None:
            r["proposed_tests"].append({
                "witness_id": w["witness_id"], "features": w["features"],
                "measurement_profile": principle["measurement_profile"],
                "parent_prediction": w["parent_prediction"],
                "rival_prediction": w["rival_prediction"],
                "required_result": "FRESH_REPLAYABLE_CORRECTION_OUTCOME",
                "if_rival_observed": "REQUEST_VERSIONED_PRINCIPLE_REVISION",
                "if_parent_observed": "REJECT_CONTRADICTING_RIVALS_FOR_THIS_CASE",
                "if_unknown": "KEEP_UNRESOLVED", "execution": "PROPOSED_ONLY"})
    r["status"] = ("PROSPECTIVE_COUNTEREXAMPLES_FOUND" if r["witnesses"]
                   else "NO_DISAGREEMENT_FOUND_IN_BOUNDED_GRAMMAR")
    return finish()
