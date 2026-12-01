"""Measured falsification as model revision experience, research only."""
import json
from unknown_variable_v29 import digest
from concept_proposal_v31 import freeze, evaluate
from live_concept_v33 import propose

SCHEMA = "ARIO_208_CONCEPT_FAILURE_REVISION_V1"

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def refs_of(rows):
    require(type(rows) is list, "bad readings")
    refs = []
    for r in rows:
        require(type(r) is dict and type(r.get("source_ref")) is str
                and r["source_ref"].strip(), "missing source")
        refs.append(r["source_ref"])
    require(len(refs) == len(set(refs)), "reused source")
    return set(refs)

def operational(p):
    c = p["concept"]
    return {"definition": c["definition"], "measurement": c["measurement"], "unit": c["unit"],
            "rivals": sorted(r["explanation"] for r in p["rivals"]),
            "experiments": sorted(digest({k:v for k,v in e.items() if k not in
                 ("id", "cost", "harm", "feasibility")}) for e in p["experiments"])}

def revise_after_failure(data, parent, expected_digest, readings, call, *,
                         model_label, instrument_catalog=None, budget=4):
    """Replay prior evidence; invite a conjecture only after usable falsification."""
    require(type(parent) is dict and type(parent.get("record")) is dict
            and digest(parent["record"]) == expected_digest == parent.get("sha256"),
            "parent mismatch")
    p = parent["record"]
    require(freeze(data, p["proposal"], budget=p["budget"],
                   permitted_instruments=p["permitted_instruments"]) == parent,
            "parent does not replay")
    refs = refs_of(readings)
    failure = evaluate(parent, expected_digest, readings)
    require(bool(p["selected"]) and
            len(failure["retained_readings"]) == len(p["selected"]) and
            failure["status"] == "ALL_DECLARED_RIVALS_CONTRADICTED",
            "need complete usable falsification of all rivals")
    experience = json.loads(json.dumps({"parent": parent, "readings": readings,
                                        "evaluation": failure}, ensure_ascii=False))
    feedback = {"previous_proposal": p["proposal"], "frozen_selected": p["selected"],
                "failed_predictions": failure["retained_readings"],
                "interpretation": "All declared rivals contradicted under supplied measurement semantics. "
                "No unique cause established. Consider construct, instrument and theory-link failures. "
                "Propose a changed operational definition, measurement or rival explanation, or abstain. "
                "Old readings inform revision but are not fresh validation."}
    request = {}
    def revision_call(system, observations):
        request["system"] = system + "\nRevise from the falsification experience or abstain."
        request["observations"] = {"original_observations": observations,
                                   "falsification_experience": feedback}
        require(len(json.dumps(request, ensure_ascii=False).encode()) <= 100000,
                "revision context exceeds bound")
        return call(request["system"], json.loads(json.dumps(request["observations"])))
    child = propose(data, revision_call, model_label=model_label,
                    instrument_catalog=instrument_catalog, budget=budget)
    status = child["status"]
    if status == "MODEL_CONCEPT_PROPOSED":
        new = child["plan"]["record"]["proposal"]
        if operational(p["proposal"]) == operational(new):
            status = "NO_OPERATIONAL_CHANGE_DEMONSTRATED"
        elif not child["plan"]["record"]["selected"]:
            status = "REVISED_CONJECTURE_NO_ELIGIBLE_TEST"
        else:
            status = "REVISED_CONJECTURE_AWAITS_FRESH_TEST"
    record = {"schema": SCHEMA, "status": status, "experience": experience,
              "experience_sha256": digest(experience), "actual_revision_request": request,
              "actual_revision_request_sha256": digest(request), "child": child,
              "used_evidence_ids": sorted(r["evidence_id"] for r in readings),
              "used_source_refs": sorted(refs), "scientific_improvement": "NOT_ESTABLISHED",
              "action_authorized": False}
    record = json.loads(json.dumps(record, ensure_ascii=False))
    return {"record": record, "sha256": digest(record)}

def evaluate_fresh_revision(revision, expected_digest, readings):
    require(type(revision) is dict and type(revision.get("record")) is dict
            and revision["record"].get("schema") == SCHEMA
            and digest(revision["record"]) == expected_digest == revision.get("sha256"),
            "revision mismatch")
    r = revision["record"]
    require(r["status"] == "REVISED_CONJECTURE_AWAITS_FRESH_TEST", "no eligible revision")
    require(not refs_of(readings) & set(r["used_source_refs"]), "reused evidence source")
    require(all(type(x.get("evidence_id")) is str for x in readings), "bad evidence id")
    require(not {x["evidence_id"] for x in readings} & set(r["used_evidence_ids"]),
            "reused evidence id")
    child = r["child"]["plan"]
    result = evaluate(child, child["sha256"], readings)
    return {"revision_sha256": expected_digest, "result": result,
            "prior_falsification_sha256": r["experience_sha256"],
            "scientific_improvement": "NOT_ESTABLISHED",
            "evidence_status": "DECLARED_NOT_AUTHENTICATED", "action_authorized": False}
