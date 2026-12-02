"""Generational concept history and conditional recovery of old predictions."""
import json
from unknown_variable_v29 import digest
from concept_proposal_v31 import freeze, evaluate
from concept_failure_learning import revise_after_failure, refs_of, require

SCHEMA = "ARIO_208_CONCEPT_LINEAGE_V1"
COMPOSITION = "ARIO_208_FRAGMENT_COMPOSITION_V1"

def copy(x):
    return json.loads(json.dumps(x, ensure_ascii=False))

def seal(r):
    r = copy(r)
    return {"record": r, "sha256": digest(r)}

def checked(history, expected):
    require(type(history) is dict and type(history.get("record")) is dict
            and history["record"].get("schema") == SCHEMA
            and digest(history["record"]) == expected == history.get("sha256"),
            "lineage digest mismatch")
    return copy(history["record"])

def generation(plan, parent=None):
    return {"plan": copy(plan), "parent_plan_sha256": parent,
            "readout": None, "attempts": []}

def start(data, plan, expected):
    p = plan["record"]
    require(plan["sha256"] == expected and
            freeze(data, p["proposal"], budget=p["budget"],
                   permitted_instruments=p["permitted_instruments"]) == plan,
            "root plan does not replay")
    return seal({"schema": SCHEMA, "data": data, "generations": [generation(plan)],
                 "recoveries": [], "used_ids": p["prior_v29"]["record"]["training_ids"],
                 "used_refs": [], "action_authorized": False})

def fresh(r, rows):
    refs = refs_of(rows)
    require(all(type(x.get("evidence_id")) is str and x["evidence_id"] for x in rows),
            "bad evidence identity")
    ids = {x["evidence_id"] for x in rows}
    require(len(ids) == len(rows), "duplicate evidence id")
    require(not ids & set(r["used_ids"]) and not refs & set(r["used_refs"]),
            "lineage evidence reuse")
    return ids, refs

def retain(r, ids, refs):
    r["used_ids"] = sorted(set(r["used_ids"]) | ids)
    r["used_refs"] = sorted(set(r["used_refs"]) | refs)

def observe(history, expected, readings):
    r = checked(history, expected)
    g = r["generations"][-1]
    require(g["readout"] is None, "generation already observed")
    require(bool(readings), "empty readout")
    ids, refs = fresh(r, readings)
    p = g["plan"]
    result = evaluate(p, p["sha256"], readings)
    g["readout"] = {"readings": copy(readings), "evaluation": result}
    retain(r, ids, refs)
    return seal(r)

def fragments(r):
    """All local predictions, including failed and unobserved, remain visible."""
    out = []
    for i, g in enumerate(r["generations"]):
        p = g["plan"]["record"]
        ev = None if g["readout"] is None else g["readout"]["evaluation"]
        usable = {} if ev is None else {
            row["reading"]["experiment_id"]: row["reading"]
            for row in ev["retained_readings"]}
        for e in p["proposal"]["experiments"]:
            for rival in p["proposal"]["rivals"]:
                rid = rival["id"]
                observed = usable.get(e["id"])
                status = ("UNTESTED" if observed is None else
                          "LOCALLY_COMPATIBLE" if observed["outcome"] in e["predictions"][rid]
                          else "LOCALLY_CONTRADICTED")
                out.append({"generation": i, "plan_sha256": g["plan"]["sha256"],
                            "experiment_id": e["id"], "rival_id": rid,
                            "concept": p["proposal"]["concept"]["name"],
                            "explanation": rival["explanation"],
                            "prediction": e["predictions"][rid], "local_status": status,
                            "global_status": ("NOT_EVALUATED" if ev is None else
                               "CONTRADICTED" if rid in ev["contradicted_rivals"]
                               else "NOT_ELIMINATED"),
                            "evidence": observed})
    return out

def inspect(history, expected):
    r = checked(history, expected)
    return {"generations": len(r["generations"]), "fragments": fragments(r),
            "recoveries": copy(r["recoveries"]), "history_sha256": expected,
            "interpretation": "LOCAL_PREDICTION_COMPATIBILITY_NOT_CONCEPT_TRUTH"}

def advance(history, expected, call, *, model_label, instrument_catalog=None, budget=4):
    r = checked(history, expected)
    require(len(r["generations"]) < 16, "generation bound reached")
    g = r["generations"][-1]
    require(g["readout"] is not None, "no generation readout")
    require(len(g["attempts"]) < 4, "revision attempt bound reached")
    old = [x for x in fragments(r) if x["generation"] < len(r["generations"]) - 1]
    # Include both supporting and contrary fragments; no selective forgetting.
    context = {"prior_generations": old, "history_sha256": expected,
               "note": "Historical observations are not fresh validation. "
                       "Local compatibility is not truth; retain contrary evidence."}
    request = {}
    def historical_call(system, observations):
        request["system"] = system + "\nReview earlier compatible and contradicted predictions."
        request["observations"] = {"current_revision": observations, "history": context}
        require(len(json.dumps(request, ensure_ascii=False).encode()) <= 200000,
                "lineage context bound exceeded")
        return call(request["system"], copy(request["observations"]))
    p = g["plan"]
    revision = revise_after_failure(r["data"], p, p["sha256"],
        g["readout"]["readings"], historical_call, model_label=model_label,
        instrument_catalog=instrument_catalog, budget=budget)
    result = revision["record"]
    attempt = {"revision": revision, "actual_history_request": request,
               "actual_history_request_sha256": digest(request)}
    g["attempts"].append(attempt)
    if result["status"] == "REVISED_CONJECTURE_AWAITS_FRESH_TEST":
        r["generations"].append(generation(result["child"]["plan"], p["sha256"]))
    return seal(r)

def freeze_composition(history, expected, ancestor, current, *, budget):
    """Pair an old locally compatible fragment of a refuted rival with new knowledge."""
    r = checked(history, expected)
    require(type(budget) is int and 0 <= budget <= 100, "bad budget")
    roster = {(x["generation"], x["experiment_id"], x["rival_id"]):x for x in fragments(r)}
    require(type(ancestor) in (list, tuple) and type(current) in (list, tuple)
            and len(ancestor) == len(current) == 3, "bad fragment key")
    a, c = roster.get(tuple(ancestor)), roster.get(tuple(current))
    require(a is not None and c is not None, "unknown fragment")
    require(a["generation"] < c["generation"] == len(r["generations"])-1,
            "need historical and current fragments")
    require(a["local_status"] == c["local_status"] == "LOCALLY_COMPATIBLE"
            and a["global_status"] == "CONTRADICTED"
            and c["global_status"] == "NOT_ELIMINATED", "fragment eligibility")
    components = []
    for f in (a,c):
        p = r["generations"][f["generation"]]["plan"]
        e = next(x for x in p["record"]["proposal"]["experiments"] if x["id"] == f["experiment_id"])
        require(e["id"] in p["record"]["selected"], "unselected test")
        scope = {k:e[k] for k in ("instrument","protocol","calibration","outcomes")}
        components.append({"fragment": f, "scope": scope, "scope_sha256": digest(scope),
                           "cost": e["cost"]})
    require(components[0]["scope_sha256"] != components[1]["scope_sha256"],
            "identical measurement scopes")
    require(sum(x["cost"] for x in components) <= budget, "composition over budget")
    return seal({"schema":COMPOSITION, "history_sha256":expected,
                 "ancestor":list(ancestor), "current":list(current), "budget":budget,
                 "components":components, "action_authorized":False})

def record_composition(history, expected, composition, composition_digest, readings):
    r = checked(history, expected)
    q = composition["record"]
    require(composition_digest == composition["sha256"] and
            freeze_composition(history, expected, q["ancestor"], q["current"],
                               budget=q["budget"]) == composition,
            "composition does not replay")
    require(type(readings) is list and len(readings) == 2, "need both component readings")
    ids, refs = fresh(r, readings)
    results = []
    for component, row in zip(q["components"], readings):
        f = component["fragment"]
        p = r["generations"][f["generation"]]["plan"]
        require(row["experiment_id"] == f["experiment_id"], "wrong component experiment")
        ev = evaluate(p, p["sha256"], [row])
        status = ("UNUSABLE" if not ev["retained_readings"] else
                  "CONTRADICTED" if f["rival_id"] in ev["contradicted_rivals"]
                  else "COMPATIBLE")
        results.append({"component":component, "evaluation":ev, "status":status})
    states = {x["status"] for x in results}
    status = ("COMPOSITION_REFUTED" if "CONTRADICTED" in states else
              "COMPOSITION_UNRESOLVED" if "UNUSABLE" in states else
              "JOINT_PREDICTIONS_COMPATIBLE_ON_DECLARED_FRESH_READINGS")
    r["recoveries"].append({"composition":composition, "readings":copy(readings),
                            "results":results, "status":status,
                            "scientific_improvement":"NOT_ESTABLISHED"})
    retain(r, ids, refs)
    return seal(r)
