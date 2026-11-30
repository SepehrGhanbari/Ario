"""Bridge replayed adaptive mismatch into the existing v0.7 revision grammar.

Each retained sample is a positive-support event, never a population law.
Revision keeps all original evidence and debits every observed experiment.
No prior reset, action execution, or empirical measurement authentication.
"""
from fractions import Fraction as F
from hashlib import sha256

from research import ario_scm_advanced_record as advanced
from research import ario_scm_research_record as base

PROFILE = "ARIO-SCM-PLANNER-REVISION-0.1"


def _supported(models):
    return len(models)<=4 and all(
        1<=len(m.endogenous_domains)<=4 and len(m.exogenous_domains)<=4
        and "Y" in m.equations and len(m.equations["Y"].parents)<=2
        and all(tuple(d)==(0,1) and all(type(v) is int for v in d)
                for d in (*m.endogenous_domains.values(),*m.exogenous_domains.values()))
        and m.endogenous_domains==models[0].endogenous_domains
        for m in models)


def revise_route(engine,modules,record):
    """Called only on the actual Planner's successfully replayed adaptive record."""
    if record["next_task"]["kind"]!="REVIEW_MODEL_SET":
        raise ValueError("Revision requires a replayed model mismatch")
    inputs=record["inputs"]
    models=[base._rebuild(engine,s) for s in inputs["models"]]
    designs=[advanced._read_design(modules["experiment_design"],s) for s in inputs["designs"]]
    menu={d.design_id:d for d in designs}
    cost=F(inputs["cost_budget"])
    harm=F(inputs["harm_budget"])
    remaining_steps=inputs["horizon"]-len(record["history"])
    for step in record["history"]:
        d=menu[step["design_id"]]
        if d.harm is None:
            raise ValueError("Replayed observation lacks declared harm")
        cost-=d.cost
        harm-=d.harm
    if cost<0 or harm<0 or remaining_steps<0:
        raise ValueError("Replayed observation exceeds budget")

    # Keep original adaptive record as the full retained parent; the derived
    # evidence IDs map exactly to its declarations and individual sample rows.
    lineage=[{"evidence_id":"population","source":"DECLARED_POPULATION_LAW",
              "evidence_refs":record["evidence_refs"]}]
    for index,step in enumerate(record["history"]):
        for row_index,_ in enumerate(step["outcome"]):
            lineage.append({"evidence_id":f"sample-{index}-{row_index}",
                            "source":"DECLARED_SUPPORT_EVENT",
                            "evidence_ref":step["evidence_ref"],
                            "design_id":step["design_id"],"row_index":row_index})
    envelope={"profile":PROFILE,"parent_record_sha256":record["record_sha256"],
              "trigger_reason":record["next_task"]["reason"],
              "evidence_lineage":lineage,"remaining_cost":str(cost),
              "remaining_harm":str(harm),"remaining_steps":remaining_steps,
              "excluded_designs":{},"revision_record":None,
              "candidate_set_completeness":"UNVERIFIED",
              "observation_authentication":"NOT_ESTABLISHED",
              "action_authorization":"NONE","authority":"NONE"}
    task={"kind":"REVIEW_MODEL_SET","reason":record["next_task"]["reason"],
          "retained_history":record["history"],
          "next_goal":"Review measurement and develop testable rival hypotheses"}

    if not _supported(models):
        envelope["status"]="OUTSIDE_V07_GRAMMAR"
        task["revision_status"]=envelope["status"]
    else:
        h=modules["hypothesis"]
        training=[h.Evidence("population",tuple(inputs["variables"]),(),
                              population=advanced._read_law(inputs["observed"]))]
        for index,step in enumerate(record["history"]):
            d=menu[step["design_id"]]
            for row_index,row in enumerate(step["outcome"]):
                training.append(h.Evidence(f"sample-{index}-{row_index}",d.query,
                                           d.intervention,event=tuple(row)))
        # v0.7 uses a prior-free one-unit ranking, not the old posterior.
        # No new sample budget is granted by the act of revising.
        eligible=[]
        for d in designs:
            if remaining_steps==0:
                envelope["excluded_designs"][d.design_id]="ADAPTIVE_HORIZON_EXHAUSTED"
            elif d.samples!=1:
                envelope["excluded_designs"][d.design_id]="V07_REQUIRES_ONE_UNIT"
            else:
                eligible.append(d)
        # Use the existing record interface; all sources and exact results
        # remain independently replayable, without a second causal evaluator.
        rr=advanced.revision(engine,modules,models,training,eligible,cost,harm,
            assumptions=record["assumptions"],
            evidence_refs=["adaptive-parent:"+record["record_sha256"]])
        envelope["revision_record"]=rr
        revised=rr["result"]["revision"]
        ranking=rr["result"]["ranking"]
        envelope["status"]=revised["status"]
        task["revision_status"]=revised["status"]
        if ranking["selected"] is not None and remaining_steps>0:
            task={"kind":"PROPOSE_EXPERIMENT",
                  "design":next(s for s in inputs["designs"] if s["id"]==ranking["selected"]),
                  "basis":"V07_PRIOR_FREE_DISCRIMINATION",
                  "revision_status":revised["status"],
                  "ranking_status":ranking["status"]}
        else:
            task["next_goal"]="Assess remaining uncertainty; no eligible discriminating test selected"
            task["ranking_status"]=ranking["status"]
    envelope["next_task"]=task
    envelope["record_sha256"]=sha256(base.canonical(envelope)).hexdigest()
    return envelope,task
