"""v0.10/v0.11 selection using existing native Workflow and Experience.

One preregistered synthetic study, one frozen candidate, one fixed validation
schedule. Split study-level alpha between monitoring and held-out promotion.
No empirical sampling, independent authentication, or automatic new study.
"""
from fractions import Fraction as F
from math import prod
from pathlib import Path
from ario_agent import AgentRequestError
from ario_workflow import run_workflow
from core.planner_experience import Experience
from research import ario_scm_planner_bridge as bridge
from research import ario_scm_adaptive_record as adaptive
from research import ario_scm_advanced_record as advanced
from research import ario_scm_research_record as base
from research import ario_scm_simulation as sim
from research import ario_scm_workflow as native

PROFILE="ARIO-SCM-STATISTICAL-STUDY-0.1"
BASELINE={"roster":"EXT_28","engine":"4f9a10deac4ef101ad51408df3fa7cc98bd6ed36",
          "integrated_and_bounds_only":{"strict_correct":22,"strict_wrong":0,"unresolved":6,
                                        "queries":27,"mean_net_regret":"773/13440"},
          "conclusion":"NO_DEMONSTRATED_ADVANTAGE_OVER_BOUNDS_ON_THIS_ROSTER",
          "source":"https://github.com/SepehrGhanbari/Ario/pull/460#issuecomment-7283517100",
          "scope":"REPORTED_FROZEN_ENGINE_INTERFACE_BLIND_NOT_OPERATOR_INDEPENDENT"}


def rational(x):
    bridge._rational(x)
    v=F(x)
    if str(v)!=x:
        raise ValueError("Noncanonical exact rational")
    return v


def read_study(declaration):
    keys={"profile","models","prior","variables","observed","designs","training_designs",
          "holdout_designs","cost_budget","harm_budget","alpha_total","threshold","adaptive_overhead",
          "assumptions","evidence_refs","world","quantiles"}
    if type(declaration) is not dict or set(declaration)!=keys or declaration["profile"]!=PROFILE:
        raise ValueError("Invalid statistical study declaration")
    if len(base.canonical(declaration))>32*1024:
        raise ValueError("Statistical declaration exceeds byte budget")
    engine,modules=bridge._load_lab(statistical=True)
    ms=[]
    for spec in bridge._seq(declaration["models"],4,2):
        bridge.preflight_model(spec)
        if len(spec["noise"])>16:
            raise ValueError("v0.11 incumbent state limit")
        m=base._rebuild(engine,spec)
        if adaptive._model(engine,m)!=spec:
            raise ValueError("Noncanonical incumbent")
        ms.append(m)
    ids={m.model_id for m in ms}
    if len(ids)!=len(ms):
        raise ValueError("Repeated incumbent")
    variables=tuple(bridge._seq(declaration["variables"],8,1))
    observed=advanced._read_law(bridge._seq(declaration["observed"],256,1))
    if len(observed)!=len(declaration["observed"]) or sum(observed.values())!=1 or any(p<=0 for p in observed.values()):
        raise ValueError("Invalid factual law")
    for m in ms:
        if m.distribution(variables)!=observed:
            raise ValueError("Incumbent factual mismatch")
    ds={}
    for spec in bridge._seq(declaration["designs"],8,1):
        if spec["samples"]!=1 or type(spec["samples"]) is not int:
            raise ValueError("Statistical workflow supports one unit per batch")
        sim.validate_declaration({"world":declaration["world"],"design":spec,"quantiles":["0"]})
        d=advanced._read_design(modules["experiment_design"],spec)
        if adaptive._design(modules["experiment_design"],d)!=spec or d.design_id in ds:
            raise ValueError("Noncanonical or repeated design")
        if len(set(d.query))!=len(d.query) or len(dict(d.intervention))!=len(d.intervention):
            raise ValueError("Duplicate measurement or intervention")
        for m in ms:
            if prod(len(m.endogenous_domains[v]) for v in d.query)>8:
                raise ValueError("Measurement domain exceeds bound")
        ds[d.design_id]=d
    train=bridge._seq(declaration["training_designs"],8,1)
    hold=bridge._seq(declaration["holdout_designs"],8,1)
    cb,hb,alpha,threshold,overhead=(rational(declaration[k]) for k in
        ("cost_budget","harm_budget","alpha_total","threshold","adaptive_overhead"))
    if not 0<alpha<1 or min(cb,hb,overhead)<0:
        raise ValueError("Invalid declared budgets")
    if sum(ds[x].cost for x in train+hold)>cb or sum(ds[x].harm for x in train+hold)>hb:
        raise ValueError("Full declared schedule exceeds cumulative budgets")
    for k in ("assumptions","evidence_refs"):
        for x in bridge._seq(declaration[k],32,1):
            base._text(x)
    prior=declaration["prior"]
    if type(prior) is not dict or set(prior)!=ids:
        raise ValueError("Invalid prior")
    prior={k:rational(v) for k,v in prior.items()}
    qs=bridge._seq(declaration["quantiles"],16,2)
    if len(qs)!=len(train)+len(hold):
        raise ValueError("Quantiles must cover both declared schedules")
    for q in qs:
        if not 0<=rational(q)<1:
            raise ValueError("Invalid synthetic quantile")
    world=base._rebuild(engine,declaration["world"])
    if adaptive._model(engine,world)!=declaration["world"] or world.distribution(variables)!=observed:
        raise ValueError("Synthetic world factual mismatch")
    for d in ds.values():
        for m in (*ms,world):
            if any(v not in m.endogenous_domains for v in d.query) or any(
                v not in m.endogenous_domains or val not in m.endogenous_domains[v] for v,val in d.intervention):
                raise ValueError("Design outside declared world")
            if any(m.endogenous_domains[v]!=ms[0].endogenous_domains[v] for v in d.query):
                raise ValueError("Different measurement domains")
    noisy=modules["noisy_research"]
    revision=modules["predictive_revision"]
    method=noisy.choose_policy(ms,prior,variables,observed,tuple(ds.values()),
                               threshold,cb,hb,overhead,horizon=2)
    # This compares declared fixed/adaptive utilities, not the v0.9 blind
    # benchmark. The statistical diagnostic schedule remains preregistered.
    method={k:advanced._result(engine,v) for k,v in method.items() if k!="plan"}
    return engine,noisy,revision,ms,ds,variables,observed,cb,hb,alpha/2,method


def run_statistical_study(declaration,workspace,ledger,experience_dir,*,max_new_steps=16):
    if type(max_new_steps) is not int or not 0<=max_new_steps<=16:
        raise ValueError("Invalid statistical execution limit")
    engine,noisy,revision,ms,ds,variables,observed,cb,hb,alpha,method=read_study(declaration)
    train_schedule=declaration["training_designs"]
    hold_schedule=declaration["holdout_designs"]
    specs={d["id"]:d for d in declaration["designs"]}
    # World and prescribed quantiles are execution fixtures, not Planner
    # evidence. Keep them out of the state used for scientific selection.
    scientific={k:v for k,v in declaration.items() if k not in ("world","quantiles")}
    study=sim.digest(declaration)
    exp=Experience(experience_dir,Path(workspace).resolve(),ledger,"SCM statistical study "+study)
    training=[]; holdout=[]; traces=[]; proposal=None; validation=None; monitor=None
    prior=None; executed=0; phase="TRAINING"; terminal=None; error=None
    rejected=[]; nonpromoted=[]; remaining_method=None
    def next_task():
        if terminal is not None:
            return terminal
        schedule=train_schedule if phase=="TRAINING" else hold_schedule
        index=len(training) if phase=="TRAINING" else len(holdout)
        return {"kind":"PROPOSE_EXPERIMENT","phase":phase,"design":specs[schedule[index]]}
    def state():
        used=[ds[x[1]] for x in training+holdout]
        return {"profile":PROFILE,"scientific_declaration":scientific,
                "training":advanced._result(engine,training),"holdout":advanced._result(engine,holdout),
                "monitor":advanced._result(engine,monitor),"proposal":proposal,"validation":validation,
                "method_comparison":method,"method_scope":"DECLARED_UTILITY_NOT_EMPIRICAL_SUPERIORITY",
                "baseline":BASELINE,"remaining_method_comparison":remaining_method,
                "remaining_cost":str(cb-sum(d.cost for d in used)),
                "remaining_harm":str(hb-sum(d.harm for d in used)),
                "alpha_monitor":str(alpha),"alpha_validation":str(alpha),
                "alpha_total":str(alpha*2),"validation_attempt_limit":1,
                "statistically_excluded_ids":rejected,"not_promoted_ids":nonpromoted,"phase":phase,"task":next_task(),
                "claim_truth":"UNKNOWN","independence":"DECLARED_NOT_AUTHENTICATED","authority":"NONE"}
    def report(status):
        st=state()
        return {"status":status,"study_sha256":study,"planner":st,"steps":traces,
                "new_workflows_executed":executed,"claim_truth":"UNKNOWN",
                "observation_kind":"SYNTHETIC_COMPUTATIONAL_SAMPLE",
                "real_world_causal_truth":"NOT_ESTABLISHED","action_authorization":"NONE"}
    def advance(workflow,step,status):
        nonlocal phase,terminal,proposal,validation,monitor,error,rejected,remaining_method
        obs=step["observation"]
        if status=="STOPPED":
            if step["status"]!="FAILED" or obs.get("ok") is not False:
                raise ValueError("Unbound failure")
            error="SCM_EXECUTION_FAILED"
            return {"status":error,"failure_kind":error,"claim_truth":"UNKNOWN"}
        if status!="COMPLETED" or step["status"]!="SUCCEEDED":
            raise ValueError("Unbound native sample")
        action=workflow["stages"][0]["task"]["actions"][0]["simulation"]
        if sim.execute(action)!=obs:
            raise ValueError("Native synthetic sample does not reproduce")
        event=("native-scm:"+workflow["workflow_id"]+":"+obs["receipt_sha256"],
               obs["design_id"],tuple(map(tuple,obs["outcome"])))
        observed_event={"evidence_ref":event[0],"design_id":event[1],"outcome":obs["outcome"]}
        previous_phase=phase
        if phase=="TRAINING":
            training.append(event)
            monitor=noisy.monitor(ms,tuple(ds.values()),[(d,o) for _,d,o in training],alpha,cb,hb)
            rejected=list(monitor["excluded_models"])
            if monitor["status"]=="MODEL_CLASS_REVIEW_REQUIRED":
                try:
                    proposal=revision.prepare(ms,variables,observed,tuple(ds.values()),training,
                                              hold_schedule,cb,hb,alpha)
                    if len(base.canonical(proposal))>64*1024:
                        raise ValueError("Frozen proposal exceeds retained budget")
                except (ValueError,ArithmeticError) as exc:
                    proposal={"status":"REVISION_UNAVAILABLE","diagnostic":str(exc)[:512],
                              "action_authorized":False}
                if proposal["status"]=="CANDIDATE_FROZEN_AWAITING_FRESH_EVIDENCE":
                    phase="HOLDOUT"
                else:
                    terminal={"kind":"REVIEW_MODEL_SET_USE_BOUNDS","reason":proposal["status"],
                              "selected_model":None}
            elif len(training)==len(train_schedule):
                # Only consider a new adaptive policy if no incumbent was
                # excluded and the exact remaining-budget utility beats fixed.
                # Do not use the original pre-observation utility as evidence.
                if not rejected:
                    likelihood=monitor["steps"][-1]["null_likelihoods"]
                    weights={i:rational(p)*likelihood[i] for i,p in declaration["prior"].items()}
                    mass=sum(weights.values())
                    if mass>0:
                        posterior={i:v/mass for i,v in weights.items()}
                        r=noisy.choose_policy(ms,posterior,variables,observed,tuple(ds.values()),
                            rational(declaration["threshold"]),monitor["remaining_cost"],
                            monitor["remaining_harm"],rational(declaration["adaptive_overhead"]),horizon=2)
                        remaining_method={k:advanced._result(engine,v) for k,v in r.items() if k!="plan"}
                        remaining_method["posterior"]={i:str(v) for i,v in posterior.items()}
                if remaining_method and remaining_method.get("selected")=="adaptive" and F(remaining_method["advantage_after_overhead"])>0:
                    terminal={"kind":"PROPOSE_ADAPTIVE_RESEARCH","selected_model":None,
                              "reason":"STRICT_DECLARED_NET_UTILITY_ADVANTAGE",
                              "remaining_cost":str(monitor["remaining_cost"]),
                              "remaining_harm":str(monitor["remaining_harm"]),
                              "scope":"PROPOSAL_ONLY_NEW_STUDY_REQUIRES_FRESH_ERROR_BUDGET"}
                else:
                    terminal={"kind":"USE_SIMPLE_BOUNDS","reason":"CLASS_NOT_REJECTED",
                              "selected_model":None,"declared_policy":(remaining_method or method).get("selected")}
        else:
            holdout.append(event)
            if len(holdout)==len(hold_schedule):
                validation=revision.validate(proposal,proposal["sha256"],holdout)
                if validation["selected_model"] is not None:
                    terminal={"kind":"USE_CONDITIONALLY_SUPPORTED_MODEL",
                              "selected_model":validation["selected_model"],
                              "reason":validation["status"],"scope":"PREDICTIVE_PREFERENCE_ONLY"}
                else:
                    nonpromoted.append(proposal["record"]["candidate"]["id"])
                    if validation["candidate_rejected"]:
                        rejected=list(dict.fromkeys(rejected+nonpromoted))
                    terminal={"kind":"REVIEW_MODEL_SET_USE_BOUNDS","selected_model":None,
                              "reason":validation["status"]}
        st=state()
        # Preserve the actual frozen forecast at the training/holdout boundary
        # even if the process stops before the first holdout workflow. Preserve
        # exact negative and positive validation results in the final OUTCOME.
        evidence={"monitor":st["monitor"]} if previous_phase=="TRAINING" else {}
        if previous_phase=="TRAINING" and proposal is not None:
            evidence["proposal"]=proposal
        if validation is not None:
            evidence["validation"]=validation
        if remaining_method is not None:
            evidence["remaining_method_comparison"]=remaining_method
        return {"status":"SCM_OBSERVATION_RETAINED","receipt_sha256":obs["receipt_sha256"],
                "observation":observed_event,"observation_kind":obs["observation_kind"],
                "next_task":st["task"],"planner_record_sha256":sim.digest(st),
                "statistical_evidence":evidence,
                "statistical_summary":{"phase":phase,"monitor_status":monitor["status"],
                  "proposal_sha256":proposal.get("sha256") if proposal else None,
                  "validation_status":validation.get("status") if validation else None,
                  "selected_model":validation.get("selected_model") if validation else None,
                  "alpha_total":str(alpha*2),"remaining_cost":st["remaining_cost"],
                  "declared_policy":(remaining_method or method).get("selected"),
                  "remaining_harm":st["remaining_harm"]},
                "claim_truth":"UNKNOWN"}
    try:
        while terminal is None and error is None:
            st=state()
            task=st["task"]
            qindex=len(training) if phase=="TRAINING" else len(train_schedule)+len(holdout)
            workflow=native._workflow(study,len(traces),declaration["world"],task["design"],
                                      [declaration["quantiles"][qindex]])
            choice={"kind":"SCM_COMPUTATIONAL_EXPERIMENT","study_sha256":study,
                    "scm_request":st,"selected_task":task,
                    "planner_record_sha256":sim.digest(st),"claim_truth":"UNKNOWN"}
            old=native._retained(exp,choice,workflow,prior)
            if old is not None:
                if old["outcome"] is None:
                    return report("SCM_RETAINED_DECISION_UNRESOLVED")
                fb=advance(workflow,old["step"],old["payload"]["status"])
                if fb!=old["payload"]["feedback"]:
                    raise ValueError("Retained statistical feedback does not reproduce")
                decision,prior=old["decision"],old["outcome"]
                source="REPLAYED_NATIVE_LEDGER"
            else:
                if executed>=max_new_steps:
                    return report("SCM_STUDY_STEP_LIMIT")
                decision=exp.begin(workflow,choice,[],prior=prior)
                with exp.execution_budget(decision):
                    outcome=run_workflow(workflow,workspace,ledger)
                executed+=1
                fb=advance(workflow,native._step(outcome["stages"]),outcome["status"])
                prior=exp.finish(decision,outcome,fb)
                exp.refresh_scm_continuation(prior)
                source="EXECUTED_NATIVE_WORKFLOW"
            traces.append({"workflow_id":workflow["workflow_id"],"design_id":task["design"]["id"],
                "phase":task["phase"],"decision_sha256":decision,"outcome_sha256":prior,
                "source":source,"feedback":fb})
        return report(error or "SCM_STUDY_TERMINAL")
    finally:
        exp.close()
