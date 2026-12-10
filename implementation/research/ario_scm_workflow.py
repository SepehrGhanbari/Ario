"""Native Workflow -> measured synthetic result -> existing SCM Planner.

No parallel ledger, hypothesis engine, or private-world input to Planner.
Original study declaration is retained in the existing Experience decisions.
Restart recomputes choices and verifies native ledger ranges before reuse.
"""
from pathlib import Path

from ario_agent import AgentRequestError
from ario_workflow import run_workflow
from core.planner_experience import Experience, native_events, digest
from research import ario_scm_planner_bridge as bridge
from research import ario_scm_simulation as simulation
from research import ario_scm_research_record as base
from research import ario_scm_adaptive_record as adaptive
from research import ario_scm_advanced_record as advanced


def _effective(result):
    return result.get("revision",{}).get("record_sha256",result["record_sha256"])


def _workflow(study, index, world, design, quantiles):
    declaration=simulation.validate_declaration({"world":world,"design":design,"quantiles":quantiles})
    ident="scm-"+study+"-"+str(index)
    return {"workflow_id":ident,"goal":"Execute selected finite SCM synthetic experiment",
            "stages":[{"stage_id":"simulate","task":{"task_id":ident+"-task",
                "goal":"Compute exact synthetic sample for the selected design",
                "actions":[{"step_id":"sample","tool":"scm_simulate","simulation":declaration}]}}]}


def _step(stages):
    if len(stages)!=1:
        raise ValueError("SCM native stage binding mismatch")
    steps=stages[0].get("task_result",{}).get("steps",[])
    if len(steps)!=1 or steps[0].get("step_id")!="sample" or steps[0].get("tool")!="scm_simulate":
        raise ValueError("SCM native step binding mismatch")
    return steps[0]


def _feedback(result, workflow, step, status):
    obs=step["observation"]
    if status=="STOPPED":
        if step["status"]!="FAILED" or obs.get("ok") is not False:
            raise ValueError("SCM failure not bound to native failed step")
        return {"status":"SCM_EXECUTION_FAILED","failure_kind":"SCM_EXECUTION_FAILED",
                "claim_truth":"UNKNOWN"},None,None
    if status!="COMPLETED" or step["status"]!="SUCCEEDED" or obs.get("ok") is not True:
        raise ValueError("SCM completion not bound to successful native sample")
    declaration=workflow["stages"][0]["task"]["actions"][0]["simulation"]
    if simulation.execute(declaration)!=obs:
        raise ValueError("Native synthetic result does not reproduce")
    observed={"design_id":obs["design_id"],"outcome":obs["outcome"],
        "evidence_ref":"native-scm:"+workflow["workflow_id"]+":"+obs["receipt_sha256"]}
    request={"record":result["record"],"observation":observed}
    if "revision" in result:
        request["revision_history"]=result.get("revision_history",[])
    fb={"status":"SCM_OBSERVATION_RETAINED","receipt_sha256":obs["receipt_sha256"],
        "observation":observed,"observation_kind":obs["observation_kind"],"claim_truth":"UNKNOWN"}
    try:
        planned=bridge.select_task(request)
    except AgentRequestError as exc:
        return {**fb,"status":"SCM_REPLAN_FAILED","error":str(exc)},request,None
    fb.update(next_task=planned["task"],planner_record_sha256=_effective(planned))
    return fb,request,planned


def _retained(exp, choice, workflow, prior):
    decisions=[row for row in exp.rows if row["payload"].get("scope")==exp.scope
               and row["payload"].get("kind")=="DECISION"
               and row["payload"].get("workflow_id")==workflow["workflow_id"]]
    if not decisions:
        return None
    if len(decisions)!=1:
        raise ValueError("Ambiguous retained SCM decision")
    row=decisions[0]; decision=row["payload"]
    if decision["choice"]!=choice or decision["workflow"]!=workflow or decision.get("prior")!=prior:
        raise ValueError("Retained SCM decision differs from recomputed choice")
    outcomes=[x for x in exp.rows if x["payload"].get("scope")==exp.scope
              and x["payload"].get("kind")=="OUTCOME" and x["payload"].get("decision")==row["sha256"]]
    if not outcomes:
        return {"decision":row["sha256"],"outcome":None}
    if len(outcomes)!=1:
        raise ValueError("Ambiguous retained SCM outcome")
    out=outcomes[0]; p=out["payload"]
    raw=exp._ledger_bytes()
    before,end=decision["ledger_before_bytes"],p["ledger_bytes"]
    if (p["workflow_id"]!=workflow["workflow_id"] or not 0<=before<end<=len(raw)
            or digest(raw[:before])!=decision["ledger_before_sha256"]
            or digest(raw[:end])!=p["ledger_sha256"]):
        raise ValueError("Retained SCM native ledger prefix mismatch")
    stages=native_events(raw,before,end,workflow["workflow_id"],p["status"])
    return {"decision":row["sha256"],"outcome":out["sha256"],"payload":p,
            "step":_step(stages)}


def run_study(declaration,workspace,ledger,experience_dir,*,max_new_steps=2):
    if type(declaration) is not dict or set(declaration)!={"record","world","quantiles"}:
        raise ValueError("SCM study requires initial record, synthetic world, and per-step quantiles")
    if type(max_new_steps) is not int or not 0<=max_new_steps<=2:
        raise ValueError("SCM new-step bound must be 0, 1 or 2")
    root=declaration["record"]
    bridge._preflight(root)
    if root["history"]:
        raise ValueError("Native study requires the initial adaptive record")
    if len(base.canonical(declaration))>64*1024:
        raise ValueError("SCM study declaration exceeds retained byte budget")
    qs=bridge._seq(declaration["quantiles"],2)
    if len(qs)!=root["inputs"]["horizon"]:
        raise ValueError("Declare quantiles for each possible step of the original horizon")
    for row in qs:
        for q in bridge._seq(row,4,1):
            bridge._rational(q)
            from fractions import Fraction
            if str(Fraction(q))!=q or not 0<=Fraction(q)<1:
                raise ValueError("Invalid predeclared quantile")
    bridge.preflight_model(declaration["world"])
    engine,modules=bridge._load_lab()
    world=base._rebuild(engine,declaration["world"])
    if adaptive._model(engine,world)!=declaration["world"]:
        raise ValueError("Noncanonical declared simulation world")
    if world.distribution(tuple(root["inputs"]["variables"]))!=advanced._read_law(root["inputs"]["observed"]):
        raise ValueError("Synthetic world does not reproduce the declared initial population")
    request={"record":root}
    result=bridge.select_task(request)
    study=simulation.digest(declaration)
    exp=Experience(experience_dir,Path(workspace).resolve(),ledger,"SCM synthetic study "+study)
    traces=[]; prior=None; executed=0
    def report(status):
        return {"status":status,"study_sha256":study,"planner":result,"steps":traces,
            "new_workflows_executed":executed,"claim_truth":"UNKNOWN",
            "observation_kind":"SYNTHETIC_COMPUTATIONAL_SAMPLE",
            "real_world_causal_truth":"NOT_ESTABLISHED","action_authorization":"NONE"}
    try:
        while result["task"]["kind"]=="PROPOSE_EXPERIMENT":
            index=len(traces)
            if index>=len(qs):
                raise ValueError("SCM selection exceeds original horizon")
            workflow=_workflow(study,index,declaration["world"],result["task"]["design"],qs[index])
            choice={"kind":"SCM_COMPUTATIONAL_EXPERIMENT","study_sha256":study,
                    "scm_request":request,"selected_task":result["task"],
                    "planner_record_sha256":_effective(result),"claim_truth":"UNKNOWN"}
            retained=_retained(exp,choice,workflow,prior)
            if retained is not None:
                if retained["outcome"] is None:
                    return report("SCM_RETAINED_DECISION_UNRESOLVED")
                fb,next_request,next_result=_feedback(result,workflow,retained["step"],retained["payload"]["status"])
                if fb!=retained["payload"]["feedback"]:
                    raise ValueError("Retained SCM feedback does not reproduce")
                decision,prior=retained["decision"],retained["outcome"]
                source="REPLAYED_NATIVE_LEDGER"
            else:
                if executed>=max_new_steps:
                    return report("SCM_STUDY_STEP_LIMIT")
                decision=exp.begin(workflow,choice,[],prior=prior)
                with exp.execution_budget(decision):
                    observed=run_workflow(workflow,workspace,ledger)
                executed+=1
                step=_step(observed["stages"])
                fb,next_request,next_result=_feedback(result,workflow,step,observed["status"])
                prior=exp.finish(decision,observed,fb)
                exp.refresh_scm_continuation(prior)
                source="EXECUTED_NATIVE_WORKFLOW"
            traces.append({"workflow_id":workflow["workflow_id"],"design_id":result["task"]["design"]["id"],
                "decision_sha256":decision,"outcome_sha256":prior,"source":source,"feedback":fb})
            if next_result is None:
                return report(fb["status"])
            request,result=next_request,next_result
        return report("SCM_STUDY_TERMINAL")
    finally:
        exp.close()
