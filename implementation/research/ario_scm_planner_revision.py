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


CONTINUATION_PROFILE = "ARIO-SCM-PLANNER-REVISION-CONTINUATION-0.1"


def continue_route(engine, modules, root, initial, observations):
    """Replay the first revision and then evaluate its frozen candidates.

    The root adaptive record remains intact. Every step is recomputed from the
    declared observations, never from a caller-supplied survivor list. No
    posterior over generated hypotheses is invented.
    """
    if type(observations) is not list or len(observations)>initial["remaining_steps"]:
        raise ValueError("Revision continuation exceeds original horizon")
    if not observations:
        return initial,initial["next_task"]
    rr=initial["revision_record"]
    if rr is None:
        raise ValueError("No revised model set to continue")
    h=modules["hypothesis"]
    d=modules["experiment_design"]
    training=[advanced._read_evidence(h,e) for e in rr["inputs"]["training"]]
    designs=[advanced._read_design(d,s) for s in root["inputs"]["designs"]]
    menu={x.design_id:x for x in designs}
    candidates=rr["result"]["revision"]["survivors"]
    cost,harm=F(initial["remaining_cost"]),F(initial["remaining_harm"])
    remaining=initial["remaining_steps"]
    task=initial["next_task"]
    parent=initial["record_sha256"]
    refs=set(root["evidence_refs"])|{x["evidence_ref"] for x in root["history"]}
    lineage=list(initial["evidence_lineage"])
    transitions=[]
    for i,obs in enumerate(observations):
        if task["kind"]!="PROPOSE_EXPERIMENT" or remaining<=0:
            raise ValueError("No selected revised experiment to observe")
        if type(obs) is not dict or set(obs)!={"design_id","outcome","evidence_ref"}:
            raise ValueError("Invalid revision observation")
        design=menu[task["design"]["id"]]
        if obs["design_id"]!=design.design_id or design.samples!=1:
            raise ValueError("Observation not for selected one-unit design")
        ref=base._text(obs["evidence_ref"])
        if ref in refs:
            raise ValueError("Reused observation reference")
        refs.add(ref)
        rows=obs["outcome"]
        if type(rows) is not list or len(rows)!=1 or type(rows[0]) is not list:
            raise ValueError("Expected one fresh sample")
        # Exact binary domain, excluding bool/int aliases.
        if len(rows[0])!=len(design.query) or any(type(v) is not int or v not in (0,1) for v in rows[0]):
            raise ValueError("Invalid binary revision observation")
        evidence=h.Evidence(f"revision-sample-{i}",design.query,design.intervention,event=tuple(rows[0]))
        cost-=design.cost
        harm-=design.harm
        remaining-=1
        if cost<0 or harm<0:
            raise ValueError("Revision observation exceeds retained budget")
        if not candidates or len(candidates)>128:
            raise ValueError("No bounded frozen candidate set")
        # First assess frozen hypotheses against the newly received sample.
        models=[base._rebuild(engine,row["model"]) for row in candidates]
        failures={m.model_id:h.mismatches(m,[evidence]) for m in models}
        survivors=[row for row in candidates if not failures[row["model"]["id"]]]
        training.append(evidence)
        lineage.append({"evidence_id":evidence.evidence_id,"source":"DECLARED_SUPPORT_EVENT",
                        "evidence_ref":ref,"design_id":design.design_id,"row_index":0})
        revision=None
        seed_ids=[]
        omitted=[]
        if not survivors:
            # Never silently resurrect original seeds. Only failed hypotheses
            # from the just-evaluated generation may seed the next grammar search.
            supported=[m for m in sorted(models,key=lambda x:x.model_id) if _supported([m])]
            seeds=supported[:4]
            seed_ids=[m.model_id for m in seeds]
            omitted=[m.model_id for m in models if m.model_id not in seed_ids]
            if seeds:
                revised=h.revise(seeds,training,"Y")
                revision=advanced._result(engine,revised)
                survivors=revision["survivors"]
                status=revision["status"]
            else:
                status="OUTSIDE_V07_GRAMMAR"
        else:
            status="FROZEN_HYPOTHESES_COMPATIBLE"
        # Prior-free ranking on survivors, with the entire evidence history,
        # without refitting those that remain compatible.
        ranking={"selected":None,"status":"ADAPTIVE_HORIZON_EXHAUSTED","rows":[],"action_authorized":False}
        if remaining>0:
            result={"survivors":[{"model":base._rebuild(engine,row["model"]),"edit":row["edit"]}
                                 for row in survivors],
                    "training_ids":tuple(sorted(e.evidence_id for e in training)),
                    "training_coverage":h._coverage(training)}
            ranking=advanced._result(engine,h.rank_tests(result,[x for x in designs if x.samples==1],
                                                        training,cost,harm))
        if ranking["selected"] is not None:
            task={"kind":"PROPOSE_EXPERIMENT","design":next(x for x in root["inputs"]["designs"] if x["id"]==ranking["selected"]),
                  "basis":"V07_PRIOR_FREE_DISCRIMINATION","revision_status":status}
        elif survivors:
            task={"kind":"STOP_RESEARCH","reason":ranking["status"],
                  "revision_status":status,"conclusion_scope":"BOUNDED_REVISED_CANDIDATES_ONLY"}
        else:
            task={"kind":"REVIEW_MODEL_SET","reason":status,
                  "revision_status":status,"conclusion_scope":"BOUNDED_GRAMMAR_ONLY"}
        step={"profile":CONTINUATION_PROFILE,"parent_record_sha256":parent,
              "root_record_sha256":root["record_sha256"],"observation":obs,
              "frozen_candidate_ids":[m.model_id for m in models],
              "frozen_candidate_failures":failures,"surviving_frozen_ids":[r["model"]["id"] for r in candidates if not failures[r["model"]["id"]]],
              "revision_seed_ids":seed_ids,"omitted_revision_seed_ids":omitted,
              "revision":revision,"survivors":survivors,"evidence_lineage":list(lineage),
              "remaining_cost":str(cost),"remaining_harm":str(harm),"remaining_steps":remaining,
              "ranking":ranking,"status":status,"next_task":task,
              "candidate_set_completeness":"UNVERIFIED","observation_authentication":"NOT_ESTABLISHED",
              "real_world_causal_truth":"NOT_ESTABLISHED","action_authorization":"NONE","authority":"NONE"}
        step["record_sha256"]=sha256(base.canonical(step)).hexdigest()
        parent=step["record_sha256"]
        transitions.append(step)
        candidates=survivors
    return {"profile":CONTINUATION_PROFILE,"initial_revision":initial,
            "history":observations,"transitions":transitions,"record_sha256":parent,
            "next_task":task,"authority":"NONE"},task
