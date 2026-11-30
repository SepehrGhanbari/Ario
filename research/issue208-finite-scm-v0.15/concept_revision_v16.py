"""v0.16: retain rival concepts and actively probe their scope.

Finite, declared role alignment; exact synthetic labels, not causal truth.
"""
from fractions import Fraction as F
from itertools import product
from concept_transfer import induce, evaluate, observe_task, _roles, _mapping, _matches
from experiment_design import nonnegative
from predictive_revision import digest

SCHEMA = "ARIO_208_CONCEPT_REVISION_V1"

def grid(roles):
    return tuple(product((0, 1), repeat=len(roles)))

def profile(task, roles):
    if tuple(task["roles"]) != roles:
        raise ValueError("Role mismatch")
    rows = {}
    for row in task["rows"]:
        b = tuple(row["bits"])
        if b not in grid(roles) or b in rows or any(type(x) is not int for x in b):
            raise ValueError("Invalid profile row")
        tv = F(row["tv"])
        label = row["discriminates"]
        if not 0 <= tv <= 1 or type(label) is not bool or label != (tv > 0):
            raise ValueError("Invalid profile label")
        rows[b] = label
    if set(rows) != set(grid(roles)):
        raise ValueError("Full finite profile required for revision")
    return tuple(rows[b] for b in grid(roles))

def symbolic(roles, labels):
    """All maximal conjunctions whose disjunction exactly covers positives.
    Canonical prime-implicant representation, not a minimum DNF claim.
    """
    points = grid(roles)
    positives = {b for b, y in zip(points, labels) if y}
    terms = []
    for t in product((None, 0, 1), repeat=len(roles)):
        covered = {b for b in points if _matches(t, b)}
        if covered and covered <= positives:
            terms.append(t)
    maximal = [t for t in terms if not any(
        u != t and all(a is None or a == b for a, b in zip(u, t))
        for u in terms)]
    return [list(t) for t in maximal]

def revise(training, parent, failed_proposal, expected_proposal_digest, models):
    """Replay v0.15 failure from SCMs; retain the earlier concept and evidence."""
    training = tuple(training)
    models = tuple(models)
    original = induce(training)
    if original != parent or original["status"] != "CONCEPT_INDUCED":
        raise ValueError("Parent not reproduced")
    p = failed_proposal["record"]
    if p["concept_sha256"] != parent["sha256"]:
        raise ValueError("Wrong parent concept")
    roles = _roles(parent["concept"]["roles"])
    if tuple(p["roles"]) != roles or p["task_id"] in parent["concept"]["training_task_ids"]:
        raise ValueError("Invalid revision task")
    failure = evaluate(failed_proposal, expected_proposal_digest, models)
    if failure["status"] != "TRANSFER_COUNTEREXAMPLE":
        raise ValueError("A replayed counterexample is required")
    task = observe_task(p["task_id"], models, p["binding"], p["query"])
    if any(tuple(t["model_digests"]) == tuple(task["model_digests"]) for t in training):
        raise ValueError("Repeated declared model pair")
    # Budget-limited original transfer is retained, but must not be confused
    # with the full exact synthetic profile used for the subsequent revision.
    groups = {}
    for t in (*training, task):
        labels = profile(t, roles)
        groups.setdefault(labels, []).append({"task_id": t["task_id"], "sha256": digest(t)})
    concepts = []
    for labels, evidence in sorted(groups.items()):
        record = {"labels": list(labels), "prime_implicants": symbolic(roles, labels)}
        concepts.append({**record, "id": digest(record), "evidence": sorted(evidence, key=lambda x:x["task_id"])})
    record = {"schema": SCHEMA, "roles": list(roles), "parent": parent,
              "counterexample": failure, "counterexample_profile": task,
              "concepts": concepts, "scope": "FINITE_EXACT_SYNTHETIC_PROFILES",
              "roster_completeness": "UNVERIFIED", "action_authorized": False}
    return {"record": record, "sha256": digest(record)}

def plan(registry, expected_digest, task_id, mapping, query, charges, *,
         cost_budget, harm_budget, history=(), measurement_charge=(0, 0)):
    """Deterministic public-only planning; replay the complete probe history.

    A label is whether exact model-law TV is positive, not a single observation.
    No target SCMs or target laws are accepted by this API.
    """
    r = registry["record"]
    if r["schema"] != SCHEMA or digest(r) != expected_digest or registry["sha256"] != expected_digest:
        raise ValueError("Registry digest mismatch")
    roles = _roles(r["roles"])
    _mapping(roles, mapping, query)
    prior_ids = {e["task_id"] for c in r["concepts"] for e in c["evidence"]}
    if type(task_id) is not str or not task_id or task_id in prior_ids:
        raise ValueError("Fresh declared task ID required")
    if not set(charges) <= set(roles):
        raise ValueError("Unknown role permission")
    cb, hb = map(nonnegative, (cost_budget, harm_budget))
    mc, mh = map(nonnegative, measurement_charge)
    charges = {k: tuple(map(nonnegative, v)) for k, v in charges.items()}
    points = grid(roles)
    candidates = list(r["concepts"])
    seen = set()
    spent_c = spent_h = F(0)
    trace = []
    def next_probe():
        if not candidates or len(seen) == len(points):
            return None
        options = []
        for i, b in enumerate(points):
            active = [a for a, x in zip(roles, b) if x]
            if b in seen or any(a not in charges for a in active):
                continue
            cost = mc + sum((charges[a][0] for a in active), F(0))
            harm = mh + sum((charges[a][1] for a in active), F(0))
            if spent_c + cost > cb or spent_h + harm > hb:
                continue
            n = sum(c["labels"][i] for c in candidates)
            split = min(n, len(candidates)-n)
            probe = {"bits": list(b), "query": query,
                     "intervention": [[mapping[a], 1] for a in active],
                     "cost": str(cost), "harm": str(harm),
                     "predicted_positive": n, "predicted_negative": len(candidates)-n}
            options.append(((-split, cost, harm, b), probe))
        return min(options, key=lambda x:x[0])[1] if options else None
    for item in history:
        p = next_probe()
        if p is None or item["bits"] != p["bits"] or type(item["label"]) is not bool:
            raise ValueError("Invalid or out-of-order probe history")
        b = tuple(p["bits"])
        i = points.index(b)
        seen.add(b)
        spent_c += F(p["cost"])
        spent_h += F(p["harm"])
        candidates = [c for c in candidates if c["labels"][i] == item["label"]]
        trace.append({"probe": p, "label": item["label"],
                      "remaining": [c["id"] for c in candidates]})
    p = next_probe()
    if not candidates:
        status = "OUTSIDE_RETAINED_CONCEPTS"
    elif len(seen) == len(points):
        status = "EXACT_PROFILE_MATCH_WITHIN_TASK"
    elif p is not None:
        status = "SCOPE_PROBE_PROPOSED" if len(candidates) > 1 else "FALSIFICATION_PROBE_PROPOSED"
    elif len(candidates) == 1:
        status = "CONDITIONAL_MATCH_UNVERIFIED"
    else:
        status = "UNRESOLVED_SCOPE"
    record = {"registry_sha256": expected_digest, "task_id": task_id,
              "binding": dict(mapping), "query": query,
              "charges": {k: [str(x) for x in v] for k,v in sorted(charges.items())},
              "cost_budget": str(cb), "harm_budget": str(hb),
              "measurement_charge": [str(mc), str(mh)],
              "trace": trace, "next_probe": p,
              "remaining": [c["id"] for c in candidates],
              "spent_cost": str(spent_c), "spent_harm": str(spent_h),
              "coverage": [len(seen), len(points)], "status": status,
              "roster_completeness": "UNVERIFIED", "independence": "NOT_AUTHENTICATED",
              "causal_truth": "NOT_ESTABLISHED", "action_authorized": False}
    return {"record": record, "sha256": digest(record)}
