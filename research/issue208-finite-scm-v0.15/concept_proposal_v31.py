"""v0.31: semantic concept proposals and frozen rival tests, research only."""
from itertools import combinations
from unknown_variable_v29 import digest, prepare

SCHEMA = "ARIO_208_CONCEPT_PROPOSAL_V1"

def _text(x):
    return type(x) is str and 0 < len(x.strip()) <= 2000

def _id(x):
    return type(x) is str and 0 < len(x) <= 80 and x.isascii() and all(c.isalnum() or c in "_-" for c in x)

def _require(condition, message):
    if not condition:
        raise ValueError(message)

def freeze(data, proposal, *, budget=4, permitted_instruments=()):
    """Receive untrusted semantic proposals as data, never execute them."""
    _require(type(budget) is int and 0 <= budget <= 100, "bad budget")
    _require(type(permitted_instruments) in (tuple, list) and all(_id(x) for x in permitted_instruments), "bad instrument allowlist")
    prior = prepare(data)
    _require(prior["record"]["residual_impurity"] != "0", "no observed residual")
    p = proposal
    _require(type(p) is dict and set(p) == {"origin", "concept", "rivals", "experiments"}, "bad proposal")
    _require(_text(p["origin"]), "missing declared origin")
    c = p["concept"]
    _require(type(c) is dict and set(c) == {"name", "definition", "rationale", "unit", "measurement", "limitations"} and all(_text(v) for v in c.values()), "bad concept")
    _require(c["name"].casefold().strip() not in {x.casefold().strip() for x in prior["record"]["known_variables"]}, "known variable renamed")
    rivals = p["rivals"]
    _require(type(rivals) is list and 2 <= len(rivals) <= 8, "need competing explanations")
    ids = set()
    for r in rivals:
        _require(type(r) is dict and set(r) == {"id", "explanation"} and _id(r["id"]) and _text(r["explanation"]), "bad rival")
        _require(r["id"] not in ids, "duplicate rival")
        ids.add(r["id"])
    _require("NULL" in ids, "missing null rival")
    es = p["experiments"]
    _require(type(es) is list and 1 <= len(es) <= 12, "bad experiment roster")
    seen, eligible, blocked = set(), [], []
    pairs = set(combinations(sorted(ids), 2))
    for e in es:
        _require(type(e) is dict and set(e) == {"id", "protocol", "instrument", "calibration", "cost", "harm", "feasibility", "outcomes", "predictions"}, "bad experiment")
        _require(_id(e["id"]) and e["id"] not in seen and _id(e["instrument"]) and _text(e["protocol"]) and _text(e["calibration"]), "bad experiment metadata")
        seen.add(e["id"])
        _require(type(e["cost"]) is int and 0 <= e["cost"] <= 100 and (e["harm"] is None or type(e["harm"]) is int and e["harm"] >= 0) and e["feasibility"] in ("DECLARED_FEASIBLE", "UNKNOWN", "UNAVAILABLE"), "bad constraints")
        o, pr = e["outcomes"], e["predictions"]
        _require(type(o) is list and 2 <= len(o) <= 8 and all(_id(x) for x in o) and len(set(o)) == len(o), "bad outcome domain")
        _require(type(pr) is dict and set(pr) == ids and all(type(v) is list and v and all(type(x) is str and x in o for x in v) and len(set(v)) == len(v) for v in pr.values()), "bad predictive supports")
        # Disjoint supports discriminate under the declared deterministic/support assumptions.
        separated = {(a, b) for a, b in pairs if not set(pr[a]) & set(pr[b])}
        why = []
        if e["instrument"] not in permitted_instruments: why.append("INSTRUMENT_NOT_PERMITTED")
        if e["harm"] != 0: why.append("HARM_UNKNOWN_OR_NONZERO")
        if e["feasibility"] != "DECLARED_FEASIBLE": why.append("FEASIBILITY_NOT_DECLARED")
        if e["cost"] > budget: why.append("OVER_BUDGET")
        if not separated: why.append("NO_DISJOINT_RIVAL_PREDICTIONS")
        if why: blocked.append({"id": e["id"], "reasons": why})
        else: eligible.append((e, separated))
    # Exact bounded fixed-design set selection, maximizing distinct rival pairs.
    best_key, chosen, covered = None, (), set()
    for n in range(len(eligible) + 1):
        for group in combinations(eligible, n):
            cost = sum(e["cost"] for e, _ in group)
            if cost > budget: continue
            coverage = set().union(*(s for _, s in group))
            names = tuple(sorted(e["id"] for e, _ in group))
            key = (-len(coverage), cost, n, names)
            if best_key is None or key < best_key:
                best_key, chosen, covered = key, names, coverage
    rec = {"schema": SCHEMA, "prior_v29": prior, "proposal": p,
           "budget": budget, "permitted_instruments": sorted(set(permitted_instruments)),
           "selected": list(chosen), "blocked": blocked,
           "unseparated_pairs": [list(pair) for pair in sorted(pairs - covered)],
           "status": "DECLARED_RIVAL_TESTS_FROZEN" if chosen else "NO_ELIGIBLE_DISCRIMINATING_TEST",
           "origin_status": "DECLARED_NOT_AUTHENTICATED", "causal_status": "NOT_ESTABLISHED",
           "action_authorized": False}
    # Detach caller-owned objects from the frozen record.
    import json
    rec = json.loads(json.dumps(rec, ensure_ascii=False))
    return {"record": rec, "sha256": digest(rec)}

def evaluate(plan, expected_digest, readings):
    """Compare fresh declared readings with frozen predictions, without refitting."""
    _require(type(plan) is dict and set(plan) == {"record", "sha256"} and type(plan["record"]) is dict and plan["record"].get("schema") == SCHEMA and digest(plan["record"]) == expected_digest == plan["sha256"], "frozen plan mismatch")
    rec = plan["record"]
    _require(type(readings) is list, "bad readings")
    rivals = {r["id"] for r in rec["proposal"]["rivals"]}
    experiments = {e["id"]: e for e in rec["proposal"]["experiments"]}
    seen = set(rec["prior_v29"]["record"]["training_ids"])
    tested, rejected, accepted, pending = set(), set(), [], []
    for r in readings:
        _require(type(r) is dict and set(r) == {"experiment_id", "evidence_id", "source_ref", "outcome", "calibration", "coverage"}, "bad reading")
        eid = r["experiment_id"]
        _require(type(eid) is str and eid in rec["selected"] and eid not in tested, "unexpected or repeated experiment")
        _require(type(r["evidence_id"]) is str and r["evidence_id"] and r["evidence_id"] not in seen and _text(r["source_ref"]), "reused or missing evidence")
        tested.add(eid)
        seen.add(r["evidence_id"])
        e = experiments[eid]
        _require(r["outcome"] in e["outcomes"] and r["calibration"] in ("DECLARED_PASS", "FAIL", "UNKNOWN") and r["coverage"] in ("COMPLETE", "INCOMPLETE", "UNKNOWN"), "bad reading status")
        if r["calibration"] != "DECLARED_PASS" or r["coverage"] != "COMPLETE":
            pending.append(dict(r))
            continue
        contrary = {h for h in rivals if r["outcome"] not in e["predictions"][h]}
        rejected |= contrary
        accepted.append({"reading": dict(r), "contradicted_declared_rivals": sorted(contrary)})
    survivors = rivals - rejected
    complete = len(accepted) == len(rec["selected"]) and bool(rec["selected"])
    status = ("ALL_DECLARED_RIVALS_CONTRADICTED" if not survivors else
              "INCOMPLETE_READOUT" if not complete else
              "ONE_DECLARED_RIVAL_REMAINS" if len(survivors) == 1 else "RIVALS_REMAIN_UNRESOLVED")
    return {"plan_sha256": expected_digest, "status": status, "survivors": sorted(survivors),
            "contradicted_rivals": sorted(rejected), "retained_readings": accepted,
            "unusable_readings": pending, "missing_experiments": sorted(set(rec["selected"]) - tested),
            "evidence_status": "DECLARED_NOT_AUTHENTICATED",
            "causal_status": "NOT_ESTABLISHED", "action_authorized": False}
