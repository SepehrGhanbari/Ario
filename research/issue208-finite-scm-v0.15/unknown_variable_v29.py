"""v0.29: bounded discovery of omitted trace variables; research only."""
import hashlib, json
from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations

SCHEMA = "ARIO_208_UNKNOWN_VARIABLE_DATA_V1"
PLAN = "ARIO_208_UNKNOWN_VARIABLE_PLAN_V1"
FIELDS = {"kind", "start", "end", "resource"}


def digest(x):
    b = json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(b).hexdigest()


def validate(d):
    keys = {"schema", "task_id", "known_variables", "trace_fields", "trace_coverage", "episodes"}
    if type(d) is not dict or set(d) != keys or d["schema"] != SCHEMA or type(d["task_id"]) is not str:
        raise ValueError("bad dataset envelope")
    k, f, rows = d["known_variables"], d["trace_fields"], d["episodes"]
    if type(k) is not list or not 1 <= len(k) <= 8 or len(set(k)) != len(k): raise ValueError("bad known variables")
    if type(f) is not list or "kind" not in f or any(type(x) is not str or x not in FIELDS for x in f) or len(set(f)) != len(f) or (("start" in f) != ("end" in f)): raise ValueError("bad trace schema")
    if d["trace_coverage"] not in ("COMPLETE", "BOUNDED", "UNKNOWN") or type(rows) is not list or not 4 <= len(rows) <= 256: raise ValueError("bad coverage/row count")
    ids, kinds = set(), set()
    for r in rows:
        if type(r) is not dict or set(r) != {"id", "outcome", "known", "events"} or type(r["id"]) is not str or not r["id"] or r["id"] in ids: raise ValueError("bad/duplicate episode")
        ids.add(r["id"])
        if type(r["outcome"]) is not int or r["outcome"] not in (0, 1) or type(r["known"]) is not dict or set(r["known"]) != set(k): raise ValueError("bad outcome/context")
        if any(type(v) not in (str, int, bool) for v in r["known"].values()): raise ValueError("non-scalar context")
        if type(r["events"]) is not list or len(r["events"]) > 64: raise ValueError("bad trace length")
        for e in r["events"]:
            if type(e) is not dict or set(e) != set(f) or type(e["kind"]) is not str or not e["kind"] or ":" in e["kind"]: raise ValueError("event/schema mismatch")
            kinds.add(e["kind"])
            if "resource" in f and (type(e["resource"]) is not str or not e["resource"]): raise ValueError("bad resource")
            if "start" in f and (type(e["start"]) is not int or type(e["end"]) is not int or e["end"] < e["start"]): raise ValueError("bad interval")
    if not 1 <= len(kinds) <= 12: raise ValueError("event vocabulary exceeds bound")
    return k, f, sorted(kinds), ids


def stratum(r, known): return tuple((n, type(r["known"][n]).__name__, r["known"][n]) for n in known)
def gini(y):
    if not y: return F(0)
    p = F(sum(y), len(y)); return 2 * p * (1 - p)


def gain(rows, vals, known):
    groups = defaultdict(list)
    for r, v in zip(rows, vals): groups[stratum(r, known)].append((r["outcome"], v))
    base = after = F(0)
    for g in groups.values():
        base += F(len(g), len(rows)) * gini([y for y, _ in g]); cells = defaultdict(list)
        for y, v in g: cells[v].append(y)
        for ys in cells.values(): after += F(len(ys), len(rows)) * gini(ys)
    return base - after, base


def peak(events):
    pts = [(e["start"], 1) for e in events if e["end"] > e["start"]] + [(e["end"], -1) for e in events if e["end"] > e["start"]]
    active = best = 0
    for _, d in sorted(pts, key=lambda x: (x[0], x[1])): active += d; best = max(best, active)
    return best


def value(s, events):
    t = s["kind"]
    if t == "EVENT_PRESENT": return any(e["kind"] == s["event"] for e in events)
    if t == "EVENT_COUNT_GE2": return sum(e["kind"] == s["event"] for e in events) >= 2
    if t == "MAX_CONCURRENCY_GE2": return peak(events) >= 2
    if t == "OVERLAP_PAIR":
        a = [e for e in events if e["kind"] == s["left"]]; b = [e for e in events if e["kind"] == s["right"]]
        return any(max(x["start"], y["start"]) < min(x["end"], y["end"]) for x in a for y in b)
    if t == "RESOURCE_CONTENTION_GE2":
        by = defaultdict(list)
        for e in events: by[e["resource"]].append(e)
        return any(peak(es) >= 2 for es in by.values())
    raise ValueError("unknown candidate")


def specs(kinds, fields):
    out = []
    for k in kinds:
        out += [{"id": f"EVENT_PRESENT:{k}", "kind": "EVENT_PRESENT", "event": k, "required": ["kind"], "cost": 1},
                {"id": f"EVENT_COUNT_GE2:{k}", "kind": "EVENT_COUNT_GE2", "event": k, "required": ["kind"], "cost": 1}]
    if {"start", "end"} <= set(fields):
        out.append({"id": "MAX_CONCURRENCY_GE2", "kind": "MAX_CONCURRENCY_GE2", "required": ["kind", "start", "end"], "cost": 2})
        for a, b in combinations(kinds, 2): out.append({"id": f"OVERLAP_PAIR:{a}:{b}", "kind": "OVERLAP_PAIR", "left": a, "right": b, "required": ["kind", "start", "end"], "cost": 2})
        if "resource" in fields: out.append({"id": "RESOURCE_CONTENTION_GE2", "kind": "RESOURCE_CONTENTION_GE2", "required": ["kind", "start", "end", "resource"], "cost": 3})
    return out


def support(rows, vals, known, minimum):
    groups = defaultdict(lambda: {False: 0, True: 0})
    for r, v in zip(rows, vals): groups[stratum(r, known)][bool(v)] += 1
    return [{"stratum": repr(k), "false": c[False], "true": c[True]} for k, c in groups.items() if min(c.values()) >= minimum]


def predictions(rows, vals, known):
    groups = defaultdict(lambda: {False: [], True: []})
    for r, v in zip(rows, vals): groups[stratum(r, known)][bool(v)].append(r["outcome"])
    return [{"stratum": repr(k), "false_rate": str(F(sum(c[False]), len(c[False]))) if c[False] else None,
             "true_rate": str(F(sum(c[True]), len(c[True]))) if c[True] else None,
             "false_n": len(c[False]), "true_n": len(c[True])} for k, c in groups.items()]


def effect(rows, vals, known):
    groups = defaultdict(lambda: {False: [], True: []})
    for r, v in zip(rows, vals): groups[stratum(r, known)][bool(v)].append(r["outcome"])
    out, n = F(0), len(rows)
    for c in groups.values():
        if c[False] and c[True]: out += F(len(c[False]) + len(c[True]), n) * (F(sum(c[True]), len(c[True])) - F(sum(c[False]), len(c[False])))
    return out


def prepare(data, *, cost_budget=4, harm_budget=0, permitted_fields=None, min_cell_support=2):
    known, fields, kinds, ids = validate(data); rows = data["episodes"]
    if type(cost_budget) is not int or cost_budget < 0 or type(harm_budget) is not int or harm_budget < 0 or type(min_cell_support) is not int or not 2 <= min_cell_support <= 32: raise ValueError("bad budget/support")
    permitted = set(fields if permitted_fields is None else permitted_fields)
    if not permitted <= FIELDS: raise ValueError("unknown permitted field")
    _, residual = gain(rows, [False] * len(rows), known)
    rec = {"schema": PLAN, "task_id": data["task_id"], "dataset_sha256": digest(data), "training_ids": sorted(ids), "known_variables": known,
           "trace_fields": fields, "trace_coverage": data["trace_coverage"], "min_cell_support": min_cell_support, "residual_impurity": str(residual),
           "candidates": [], "blocked": [], "instrument_requirements": [], "instrument_experiment": None, "selected_candidate_id": None, "co_best_gain_candidate_ids": [],
           "completeness": "WITHIN_DECLARED_TRACE_GRAMMAR_ONLY", "causal_status": "NOT_ESTABLISHED", "action_authorized": False}
    if residual == 0: return {"status": "NO_RESIDUAL_AFTER_KNOWN_CONTEXT", "record": rec, "sha256": digest(rec), "action_authorized": False}
    ss = specs(kinds, fields)
    if len(ss) > 64: raise ValueError("candidate grammar exceeds budget; no silent truncation")
    if not {"start", "end"} <= set(fields):
        rec["instrument_requirements"].append({"candidate_id": "MAX_CONCURRENCY_GE2", "required": ["kind", "start", "end"], "status": "NEW_INSTRUMENT_REQUIRED"})
        rec["instrument_experiment"] = {"kind": "PROSPECTIVE_INSTRUMENTATION_PILOT", "candidate_id": "MAX_CONCURRENCY_GE2",
            "construct": "Peak simultaneous active operations per episode", "unit": "one new episode", "stratify_by": known,
            "required_fields": ["kind", "start", "end"], "minimum_new_episodes_per_known_stratum": 4,
            "protocol": "For every permitted operation, record its kind and monotonic start/end timestamps in one clock domain; use half-open intervals and do not capture payload content.",
            "holdout_ids_must_be_new": True, "no_intervention": True, "causal_status": "NOT_ESTABLISHED", "action_authorized": False}
    found = []
    for s in ss:
        if not set(s["required"]) <= permitted or s["cost"] > cost_budget:
            rec["blocked"].append(s["id"]); continue
        vals = [value(s, r["events"]) for r in rows]
        if len(set(vals)) < 2 or min(vals.count(v) for v in set(vals)) < min_cell_support or not support(rows, vals, known, min_cell_support): continue
        g, _ = gain(rows, vals, known)
        if g > 0: found.append({"id": s["id"], "spec": s, "gain": str(g), "effect": str(effect(rows, vals, known)), "support": support(rows, vals, known, min_cell_support), "training_predictions": predictions(rows, vals, known), "epistemic_status": "TRAINING_ASSOCIATION_ONLY"})
    found.sort(key=lambda x: (-F(x["gain"]), x["spec"]["cost"], x["id"])); rec["candidates"] = found
    if not found:
        status = "NEW_INSTRUMENT_REQUIRED" if rec["instrument_requirements"] else "NO_SUPPORTED_CANDIDATE_IN_BOUNDED_GRAMMAR"
        return {"status": status, "record": rec, "sha256": digest(rec), "action_authorized": False}
    best = found[0]; tied = [x for x in found if x["gain"] == best["gain"]]
    rec["selected_candidate_id"] = best["id"]; rec["co_best_gain_candidate_ids"] = [x["id"] for x in tied]
    rec["experiment"] = {"kind": "PROSPECTIVE_HOLDOUT_MEASUREMENT_ONLY", "candidate_id": best["id"], "stratify_by": known,
        "required_fields": best["spec"]["required"], "minimum_units_per_value_within_stratum": min_cell_support,
        "predictions_frozen_before_readout": True, "holdout_ids_must_be_new": True, "do_not_refit_before_evaluation": True,
        "protocol": "Capture required fields in a predeclared observation window; interval features use monotonic start/end timestamps and half-open intervals.",
        "confounder_review": ["workload intensity", "environment/version", "resource pressure"], "action_authorized": False}
    status = "AMBIGUOUS_CO_BEST_CANDIDATES" if len(tied) > 1 else "MEASUREMENT_EXPERIMENT_READY"
    if data["trace_coverage"] != "COMPLETE": status = "CANDIDATE_FOUND_IN_INCOMPLETE_TRACE"
    return {"status": status, "record": rec, "sha256": digest(rec), "action_authorized": False}


def evaluate(plan, expected_digest, holdout):
    if type(plan) is not dict or type(plan.get("record")) is not dict or plan["record"].get("schema") != PLAN or digest(plan["record"]) != expected_digest or plan.get("sha256") != expected_digest: raise ValueError("plan digest mismatch")
    rec = plan["record"]
    if not rec["selected_candidate_id"]: return {"status": "NO_FROZEN_CANDIDATE", "action_authorized": False}
    known, fields, _, ids = validate(holdout)
    if known != rec["known_variables"] or holdout["task_id"] == rec["task_id"] or ids & set(rec["training_ids"]): raise ValueError("holdout scope mismatch or training ID reuse")
    c = next(x for x in rec["candidates"] if x["id"] == rec["selected_candidate_id"]); s = c["spec"]
    if not set(s["required"]) <= set(fields): return {"status": "MEASUREMENT_UNAVAILABLE", "action_authorized": False}
    rows = holdout["episodes"]; vals = [value(s, r["events"]) for r in rows]; sup = support(rows, vals, known, rec["min_cell_support"])
    counts = [vals.count(v) for v in set(vals)]
    if len(counts) < 2 or min(counts) < rec["min_cell_support"] or not sup: return {"status": "INSUFFICIENT_HOLDOUT_SUPPORT", "action_authorized": False}
    g, baseline = gain(rows, vals, known); e = effect(rows, vals, known); old = F(c["effect"]); same = (e > 0 and old > 0) or (e < 0 and old < 0)
    status = "PREDICTIVE_PATTERN_REPLICATED" if g > 0 and same and holdout["trace_coverage"] == "COMPLETE" else "PATTERN_OBSERVED_IN_INCOMPLETE_HOLDOUT" if g > 0 and same else "CANDIDATE_REFUTED"
    return {"status": status, "candidate_id": c["id"], "training_dataset_sha256": rec["dataset_sha256"], "holdout_dataset_sha256": digest(holdout),
        "holdout_trace_coverage": holdout["trace_coverage"], "training_gain": c["gain"], "holdout_gain": str(g), "training_effect": str(old), "holdout_effect": str(e),
        "causal_status": "NOT_ESTABLISHED", "interpretation": "PREDICTIVE_ASSOCIATION_ONLY_NOT_CAUSAL", "action_authorized": False}