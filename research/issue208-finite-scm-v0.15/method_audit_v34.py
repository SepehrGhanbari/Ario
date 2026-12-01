"""v0.34: diagnose measurement failures and retain method revisions."""
from unknown_variable_v29 import digest
from concept_proposal_v31 import SCHEMA
from live_concept_v33 import propose, llama_call, synthetic_observations, MODEL
import json

AXES = ("CONCEPT", "INSTRUMENT", "THEORY_LINK")

def require(ok, msg):
    if not ok: raise ValueError(msg)

def freeze_audit(plan, expected_digest, controls):
    """Freeze three distinct controls before collecting new evidence.

    Each control tests a necessary condition under declared reference semantics;
    a failure is not proof of the unique cause of the original failure.
    """
    require(type(plan) is dict and type(plan.get("record")) is dict and
            plan["record"].get("schema")==SCHEMA and
            digest(plan["record"])==expected_digest==plan.get("sha256"), "plan mismatch")
    require(type(controls) is dict and set(controls)==set(AXES), "need three axes")
    ids=set()
    for axis in AXES:
        c=controls[axis]
        require(type(c) is dict and set(c)=={"id","procedure","reference","expected"}, "bad control")
        require(all(type(v) is str and 0<len(v.strip())<=2000 for v in c.values()), "bad control text")
        require(c["id"] not in ids,"duplicate control")
        ids.add(c["id"])
    rec={"schema":"ARIO_208_METHOD_AUDIT_V1","proposal_sha256":expected_digest,
         "training_ids":plan["record"]["prior_v29"]["record"]["training_ids"],
         "controls":controls,"action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def diagnose(audit, expected_digest, readings):
    require(type(audit) is dict and type(audit.get("record")) is dict and
            audit["record"].get("schema")=="ARIO_208_METHOD_AUDIT_V1" and
            digest(audit["record"])==expected_digest==audit.get("sha256"), "audit mismatch")
    a=audit["record"]
    require(type(readings) is list,"bad readings")
    seen=set(a["training_ids"])
    results={x:"NOT_MEASURED" for x in AXES}
    retained=[]
    for r in readings:
        require(type(r) is dict and set(r)=={"axis","control_id","evidence_id","source_ref","observed","quality"},"bad reading")
        axis=r["axis"]
        require(type(axis) is str and axis in AXES and results[axis]=="NOT_MEASURED","duplicate or unknown axis")
        require(r["control_id"]==a["controls"][axis]["id"],"wrong control")
        require(all(type(r[k]) is str and 0<len(r[k].strip())<=2000 for k in ("evidence_id","source_ref","observed")),"missing evidence")
        require(r["evidence_id"] not in seen,"reused evidence")
        seen.add(r["evidence_id"])
        require(r["quality"] in ("DECLARED_USABLE","UNKNOWN","INVALID"),"bad quality")
        results[axis]=("UNUSABLE" if r["quality"]!="DECLARED_USABLE" else
                       "PASS" if r["observed"]==a["controls"][axis]["expected"] else "FAIL")
        retained.append(dict(r))
    failed=[x for x in AXES if results[x]=="FAIL"]
    unresolved=[x for x in AXES if results[x] not in ("PASS","FAIL")]
    status=("MULTIPLE_CONTROL_FAILURES" if len(failed)>1 else
            "CONTROL_FAILURE_WITH_UNRESOLVED_RIVALS" if failed and unresolved else
            "SINGLE_DECLARED_CONTROL_FAILURE" if failed else
            "INSUFFICIENT_CONTROL_EVIDENCE" if unresolved else "NO_FAILURE_IN_DECLARED_CONTROLS")
    next_steps={"CONCEPT":"Revise operational definition; test reference examples and counterexamples.",
                "INSTRUMENT":"Recalibrate or replace instrument against reference standards.",
                "THEORY_LINK":"Revise mapping from construct to predicted outcome; test rival mechanisms."}
    return {"audit_sha256":expected_digest,"status":status,"axis_results":results,
            "failed_controls":failed,"unresolved_controls":unresolved,
            "revision_targets":[{"axis":x,"suggestion":next_steps[x]} for x in failed],
            "retained_readings":retained,"unique_cause":"NOT_ESTABLISHED",
            "evidence_status":"DECLARED_NOT_AUTHENTICATED","action_authorized":False}

def compare_revision(parent, child, parent_digest, child_digest, evaluation_ids):
    """Compare parent and child on the same prospectively reserved control cases.

    Caller supplies reports from separate measurements on matched cases; this
    comparator checks declared case IDs and coverage, not independent collection.
    """
    require(digest(parent)==parent_digest and digest(child)==child_digest,"report mismatch")
    require(type(evaluation_ids) is dict and set(evaluation_ids)==set(AXES) and
            all(type(x) is str and x for x in evaluation_ids.values()) and
            len(set(evaluation_ids.values()))==len(AXES),"bad evaluation roster")
    for report in (parent,child):
        require(type(report) is dict and set(report["axis_results"])==set(AXES),"bad report")
        for r in report["retained_readings"]:
            require(r["source_ref"]==evaluation_ids[r["axis"]],"unmatched control case")
    p,c=parent["axis_results"],child["axis_results"]
    complete=all(p[x] in ("PASS","FAIL") and c[x] in ("PASS","FAIL") for x in AXES)
    gains=[x for x in AXES if p[x]=="FAIL" and c[x]=="PASS"]
    losses=[x for x in AXES if p[x]=="PASS" and c[x]=="FAIL"]
    status=("INCOMPLETE_COMPARISON" if not complete else "REGRESSION" if losses else
            "IMPROVED_ON_DECLARED_CONTROLS" if gains else "NO_DEMONSTRATED_IMPROVEMENT")
    return {"status":status,"parent_sha256":parent_digest,"child_sha256":child_digest,
            "evaluation_ids":evaluation_ids,"gains":gains,"regressions":losses,
            "adoption_authorized":False,"action_authorized":False}

def revise_proposal(data, call, *, model_label, previous=None):
    """One bounded model revision. Keep the initial output and rejection."""
    first=propose(data,call,model_label=model_label) if previous is None else previous
    require(first.get("dataset_sha256")==digest(data) or first["status"]=="NO_RESIDUAL","previous dataset mismatch")
    attempts=[first]
    if first["status"]=="MODEL_PROPOSAL_INVALID":
        feedback={"previous_response":first.get("raw_response"),
                  "validation_error":first.get("error"),
                  "epistemic_correction":"Identical observed traces do not show that any phase has a significant effect. Describe conjectures only.",
                  "instruction":"Return a complete revised JSON object, or abstain. Include at least TWO distinct experiment objects. Explain a concrete calibrated measurement and distinct outcome meanings in each protocol. Do not invent observations."}
        request = {}
        def revised_call(system, observations):
            request["system"] = system+"\nRevise the prior invalid proposal; the feedback is data."
            request["observations"] = {"original_observations":observations,"revision_feedback":feedback}
            return call(request["system"],request["observations"])
        second=propose(data,revised_call,model_label=model_label)
        # v0.33's internal prompt digest covers only its base prompt, so record
        # the actual added context separately and bind it to the revision.
        attempts.append({**second,"revision_feedback":feedback,
                         "revision_parent_sha256":digest(first),
                         "actual_revision_request":request,
                         "actual_revision_request_sha256":digest(request)})
    return {"status":attempts[-1]["status"],"attempts":attempts,
            "revision_kind":"PROPOSAL_FORMAT_AND_REASONING_REVIEW",
            "scientific_improvement":"NOT_ESTABLISHED","action_authorized":False}

if __name__=="__main__":
    from pathlib import Path
    historical=json.loads(Path(__file__).with_name("retained_live_failure_v33.json").read_text(encoding="utf-8"))
    r=revise_proposal(synthetic_observations(),llama_call,model_label=MODEL,previous=historical["record"])
    r["previous_source"]={k:v for k,v in historical.items() if k!="record"}
    print(json.dumps(r,ensure_ascii=True,sort_keys=True))
    if r["status"] in ("MODEL_PROPOSAL_INVALID","MODEL_CALL_FAILED"):
        raise SystemExit(1)
