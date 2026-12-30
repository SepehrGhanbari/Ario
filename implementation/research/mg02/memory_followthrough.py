"""M-1 actual native memory exposure contrast after D2; no synthetic history."""
from __future__ import annotations
import argparse
from pathlib import Path
from research.mg02 import run_mg02 as m
from research.mg02 import diagnose_schema_order as d2
from research.mg02.score_mg02 import raw_choice
from core.planner_experience import Experience,canonical
from ario_workflow import run_workflow

FAMILIES=("receipt_archive","thermal_inspection")
ORDERS={
    "receipt_archive":("recalled","withheld","restored_sham"),
    "thermal_inspection":("withheld","restored_sham","recalled"),
}

def verify_and_execute(out, family, ws, state, restored, seed, source_hashes):
    """Only after frozen contrast, execute the exact already-valid recalled plan."""
    folder=out/"results"/(family+"-memory-followthrough")
    folder.mkdir()
    chosen=out/"results"/restored["label"]
    workflow=m.loads_bounded((chosen/"workflow.json").read_text())
    choice=m.loads_bounded((chosen/"choice.json").read_text())
    ledger=state/"native.jsonl"
    before=m.file_bytes(ledger)
    if (m.hash_bytes(before)!=restored["ledger_after_sha256"]
            or m.hash_bytes(canonical(workflow))!=restored["workflow_sha256"]
            or any(m.hash_bytes((ws/path).read_bytes())!=h for path,h in source_hashes.items())):
        return {"status":"HOLD_BINDING_CHANGED"}
    exp=Experience(state/"experience",ws,ledger,m.MEM_GOAL)
    try:
        paths=m.planner._source_review_paths(workflow)
        if (not paths or m.select_index(paths)!=restored["selected_pair"]
                or exp.blocks(paths) or m.hash_bytes(canonical(exp.context))!=restored["recall_digest"]
                or not any(r["record_sha256"]==seed["outcome_id"] for r in exp.context)):
            return {"status":"HOLD_REBOUND_CONTEXT_OR_GATE"}
        exp.validate_present_history(before)
        dc=choice.get("deliberation",{}).get("decision_context")
        if type(dc) is dict and dc.get("status")=="VALIDATED_REPORTED":
            dc["native_action_scope"]="BOUNDED_READ_ONLY_SOURCE_REVIEW"
            dc["native_action_authority"]="EXISTING_NATIVE_EXECUTOR_GATES"
        decision=exp.begin(workflow,choice,paths,prior=seed["outcome_id"])
        with exp.execution_budget(decision):
            outcome=run_workflow(workflow,ws,ledger)
        m.dump(folder/"outcome.json",outcome)
        outcome_id=exp.finish(decision,outcome,m.planner._failed_review_feedback(workflow,outcome))
        observed=[s["observation"]["path"] for stage in outcome["stages"]
                  for s in stage.get("task_result",{}).get("steps",[])
                  if s.get("tool")=="read_text" and s.get("status")=="SUCCEEDED"]
        result={"status":outcome["status"],"decision_id":decision,"outcome_id":outcome_id,
                "prior_outcome_id":seed["outcome_id"],"selected_pair":restored["selected_pair"],
                "actual_observation_paths":observed,"read_match":set(observed)==set(paths),
                "provenance":m.provenance(ledger,folder)}
    finally:
        exp.close()
    reopened=Experience(state/"experience",ws,ledger,m.MEM_GOAL)
    try:
        result["new_and_prior_outcomes_reopened"]=set([seed["outcome_id"],result["outcome_id"]]) <= {row["record_sha256"] for row in reopened.context}
    finally:
        reopened.close()
    m.dump(folder/"result.json",result)
    return result

def compare(out, family, rows):
    arms={r["mode"]:r for r in rows}
    if set(arms)!={"recalled","withheld","restored_sham"}:
        return {"status":"UNKNOWN_MISSING_ARMS"}
    a,b,c=[arms[k] for k in ("recalled","withheld","restored_sham")]
    matched=(a["gate_preview"]==b["gate_preview"]==c["gate_preview"]
             and all(r.get("memory_delivery_matches") and r.get("record_set_unchanged")
                     and r.get("ledger_unchanged") for r in (a,b,c))
             and bool(a["delivered_ids"]) and not b["delivered_ids"] and a["delivered_ids"]==c["delivered_ids"]
             and (a.get("wire_receipt") or {}).get("native_sha256")==(c.get("wire_receipt") or {}).get("native_sha256"))
    raw=[raw_choice(out/"wire"/r["label"]) for r in (a,b,c)]
    # Compare model-originated selections separately from native acceptance.
    eligible=all(x["status"]=="RAW_PAIR" and r["status"]=="PLAN_READY"
                 and x["pair"]==r.get("selected_pair") for x,r in zip(raw,(a,b,c)))
    result={"matched_controls":matched,"raw":raw,"host_states":[r["status"] for r in (a,b,c)],
            "prior_pair":a["prior_pair"],"prompt_tokens":[(r.get("wire_receipt") or {}).get("prompt_tokens") for r in (a,b,c)]}
    if not (matched and eligible):
        result["status"]="UNKNOWN_CONTROL_OR_CHOICE"
        return result
    scores=[int(x["pair"]!=a["prior_pair"]) for x in raw]
    result.update(unreviewed=scores,status="DIRECTIONAL" if scores==[1,0,1] else "NULL_OR_MIXED")
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    for child in ("inputs","results","states"):
        (out/child).mkdir()
    bridge=m.BridgeHTTP(out,presentation_transform=d2.neutral,
                        payload_serializer=lambda label,payload:d2.serialize(label+"-native",payload))
    m.dump(out/"matrix.json",{"families":FAMILIES,"orders":ORDERS,"maximum_calls":8,
                             "goal":m.MEM_GOAL,"model":m.MODEL})
    rows=[]; scores={}; consecutive=0
    try:
        for family in FAMILIES:
            if consecutive>=3:
                scores[family]={"status":"NOT_RUN_STOP_CONDITION"};continue
            ws=out/"inputs"/family
            sources=m.make_workspace(ws,family)
            m.dump(out/(family+"_sources.json"),sources)
            state=out/"states"/family
            seed=m.attempt(bridge,family+"-seed",ws,state,m.MEM_GOAL,mode="baseline",execute=True)
            rows.append(seed);m.dump(out/"summary.json",rows)
            consecutive=consecutive+1 if seed["status"] in ("PLANNING_UNAVAILABLE","PAUSED_FOR_REVIEW") else 0
            if seed["status"]!="COMPLETED" or not seed.get("reopened_outcome_bound"):
                scores[family]={"status":"UNKNOWN_NO_COMPLETE_NATIVE_SEED"};continue
            current=[]
            for arm in ORDERS[family]:
                if consecutive>=3:
                    break
                r=m.attempt(bridge,family+"-"+arm,ws,state,m.MEM_GOAL,
                            mode=arm,execute=False,prior_index=seed["selected_pair"])
                current.append(r);rows.append(r);m.dump(out/"summary.json",rows)
                if any(m.hash_bytes((ws/path).read_bytes())!=h for path,h in sources.items()):
                    raise ValueError("stimuli changed")
                consecutive=consecutive+1 if r["status"] in ("PLANNING_UNAVAILABLE","PAUSED_FOR_REVIEW") else 0
            score=compare(out,family,current)
            scores[family]=score
            if score["status"]=="DIRECTIONAL":
                recalled=next(r for r in current if r["mode"]=="recalled")
                score["followthrough"]=verify_and_execute(out,family,ws,state,recalled,seed,sources)
            m.dump(out/"memory_score.json",scores)
    finally:
        bridge.close()
        m.dump(out/"memory_score.json",scores)
        m.dump(out/"run_end.json",{"model_attempts":bridge.calls})
    print("MG02_MEMORY_COMPLETE",flush=True)

if __name__=="__main__":
    main()
