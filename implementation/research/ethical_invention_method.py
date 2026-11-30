"""Evaluate a change in the invention method, not just a new schedule.

Bounded research consumer. The existing binary-collision model is challenged
by an explicit grammar extension: attenuated residual effects and longer
residual windows. No unrestricted model invention or empirical causality.
"""
from dataclasses import asdict, replace
from itertools import product, combinations

from research import ethical_capability_revision as revision
from research import ethical_capability_design as design
from research import principle_conflict as conflict
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE="ARIO-INVENTION-METHOD-REVIEW-0.1"


def _simulate(s,m,base,penalty,delay,channel,p,c,g,attenuated):
    # Direct collisions retain the original full penalty. Only the residual
    # contribution changes. Outward rounding preserves integer intervals.
    q=replace(p,channels_coupled=True) if c else p
    direct=design._simulate(s,m,base,penalty,delay,channel,q)
    if not attenuated or direct["collision"]:
        return revision._simulate(s,m,base,penalty,delay,channel,p,c,g)
    half={k:paired.Harm(h.lower//2,(h.upper+1)//2,h.evidence_refs)
          for k,h in penalty.items()}
    return revision._simulate(s,m,base,half,delay,channel,p,c,g)


def assess(principles, *, expected_parent_sha256, training, validation,
           **kwargs):
    """Replay old method; compare a predeclared extension on separate cases.

    Training and validation are declared observations on different registered
    design/probe pairs, not independently collected or blinded evidence.
    Selection uses training only. All compatible training models must survive
    validation before a new method receives bounded support.
    """
    old=revision.revise(principles,expected_parent_sha256=expected_parent_sha256,
                        observations=training,**kwargs)
    r={"profile":PROFILE,"prior_revision":old,"prior_revision_sha256":old["record_sha256"],
       "status":"UNKNOWN","diagnosis":[],"validation":[],"method_comparison":None,
       "extended_models":[],"selected_training_models":[],"validation_results":[],
       "redesigns":[],"diagnostic_proposal":None,"unresolved":[],
       "next_review":"REVIEW_INPUTS","method_change_installed":False,
       "independent_validation":"NOT_ESTABLISHED","causal_explanation":"NOT_ESTABLISHED",
       "empirical_effect":"NOT_ESTABLISHED","action_authorization":"NONE",
       "historical_mutation":"NONE","experiment_execution":"NOT_PERFORMED"}

    def finish():
        r["unresolved"]=sorted(set(r["unresolved"]))
        r["record_sha256"]=prevention._digest(r)
        return r

    if old["status"]=="UNKNOWN":
        r["unresolved"].append("PRIOR_REVISION_NOT_ESTABLISHED")
        return finish()
    parent=old["parent"]
    m=kwargs["resource_model"]
    h=next(h for h in parent["parent"]["capability_hypotheses"]
           if h["hypothesis_id"]==parent["hypothesis_id"])
    base=design._read_harms(h["conditional_option"]["outcomes"])
    penalty=design._read_harms(h["target_interaction"]["effects"])
    keys=set(base)
    delay=design._harm_map(m.delay_harm,keys)
    channel=design._harm_map(m.channel_harm,keys)
    ds={d["design_id"]:d["nominal"] for d in parent["designs"]}
    ps={p.probe_id:p for p in kwargs.get("probes",())}
    allowed={(x["probe"]["probe_id"],p["design_id"])
             for x in parent["experiment_candidates"] for p in x["predictions"]}
    if type(validation) is not tuple or not 1<=len(validation)<=8:
        r["unresolved"].append("FRESH_VALIDATION_REQUIRED")
        return finish()
    # The old method already validates the training observations; preserve
    # identity, evidence and design/probe disjointness across both partitions.
    def refs(o):
        return set(o.evidence_refs)|{x for row in o.outcomes for x in row.harm.evidence_refs}
    seen={o.observation_ref for o in training}
    used={(o.probe_id,o.design_id) for o in training}
    evidence=set().union(*(refs(o) for o in training))
    for o in validation:
        if (type(o) is not revision.Observation or not all(paired._id(v) for v in
                (o.observation_ref,o.design_id,o.probe_id))
                or o.observation_ref in seen or (o.probe_id,o.design_id) in used
                or (o.probe_id,o.design_id) not in allowed or not paired._refs(o.evidence_refs)
                or design._harm_map(o.outcomes,keys) is None
                or (o.collision is not None and type(o.collision) is not bool)
                or (o.makespan is not None and not design._int(o.makespan,1,16))):
            r["unresolved"].append("INVALID_OR_REUSED_VALIDATION_CASE")
            return finish()
        if evidence&refs(o):
            r["unresolved"].append("REUSED_VALIDATION_EVIDENCE")
            return finish()
        evidence.update(refs(o))
        used.add((o.probe_id,o.design_id))
        seen.add(o.observation_ref)
    train=sorted(training,key=lambda o:o.observation_ref)
    hold=sorted(validation,key=lambda o:o.observation_ref)
    r["validation"]=[asdict(o) for o in hold]
    # Do not conflate no robust schedule, ambiguous evidence and no model fit.
    if old["status"]=="HYPOTHESIS_SPACE_EXHAUSTED":
        r["diagnosis"].append("ORIGINAL_HYPOTHESIS_GRAMMAR_EXHAUSTED")
    elif old["status"]=="NO_ROBUST_REDESIGN_FOUND":
        r["diagnosis"].append("DESIGN_SEARCH_CONSTRAINED_UNDER_SURVIVING_MODELS")
    elif len(old["survivors"])>1:
        r["diagnosis"].append("OBSERVATIONS_DO_NOT_IDENTIFY_UNIQUE_MODEL")
    if not parent["selected_experiment"]:
        r["diagnosis"].append("NO_DISCRIMINATING_PROBE_SELECTED")
    def predictions(params,cases):
        c,g,a=params
        rows=[]
        for o in cases:
            d=ds[o.design_id]
            s=_simulate((tuple(d["starts"]),tuple(d["lanes"])),m,base,penalty,delay,channel,
                        ps[o.probe_id],c,g,a)
            rows.append({"observation_ref":o.observation_ref,"prediction":s,
                         "mismatches":revision._compatible(s,o,design._harm_map(o.outcomes,keys))})
        return rows
    def fits(rows):
        return not any(x["mismatches"] for x in rows)
    def mid(params):
        return "method-model:"+":".join(str(int(x)) for x in params)
    try:
        original=[(c,g,False) for c,g in product((False,True),range(3))]
        original_fits=[p for p in original if fits(predictions(p,train))]
        old_hold=[{"model_id":mid(p),"comparisons":predictions(p,hold)} for p in original_fits]
        r["method_comparison"]={"original_hypothesis_count":len(original),
            "original_training_compatible_count":len(original_fits),
            "original_validation_compatible_count":sum(fits(x["comparisons"]) for x in old_hold),
            "original_validation_results":old_hold,
            "extension_hypothesis_count":0}
        # A mere failure to find a safe schedule is not evidence the model
        # grammar is false. Extend only if the old predictions were refuted.
        if original_fits:
            r["status"]="METHOD_EXTENSION_NOT_JUSTIFIED"
            r["next_review"]="REVIEW_SEARCH_CONSTRAINTS_OR_COLLECT_BETTER_EVIDENCE"
            return finish()
        extended=[(c,g,a) for c,g,a in product((False,True),range(5),(False,True))
                  if g>0 or not a]
        selected=[]
        for p in extended:
            comparisons=predictions(p,train)
            compatible=fits(comparisons)
            r["extended_models"].append({"model_id":mid(p),"persistent_coupling":p[0],
                "residual_window":p[1],"attenuated_residual":p[2],
                "training_compatible":compatible,"comparisons":comparisons})
            if compatible:
                selected.append(p)
        r["method_comparison"]["extension_hypothesis_count"]=len(extended)
        r["selected_training_models"]=[mid(p) for p in selected]
        if not selected:
            r["status"]="EXTENDED_GRAMMAR_EXHAUSTED"
            r["next_review"]="REQUEST_NEW_MECHANISM_OR_MEASUREMENT_MODEL"
            return finish()
        for p in selected:
            comparisons=predictions(p,hold)
            r["validation_results"].append({"model_id":mid(p),"compatible":fits(comparisons),
                                             "comparisons":comparisons})
        if not all(x["compatible"] for x in r["validation_results"]):
            r["status"]="METHOD_EXTENSION_VALIDATION_NOT_PASSED"
            r["next_review"]="REVISE_METHOD_WITH_NEW_VALIDATION_CASES"
            return finish()
        # Compare diagnostic probes and produce redesigns under all selected
        # models; use nominal + all measured contexts, without changing bounds.
        nominal=design.Probe("nominal",(0,0),False,1,"nominal-context")
        contexts=[nominal]+[ps[k] for k in sorted({o.probe_id for o in train+hold})]
        schedules=[(st,(0,lane)) for st in product(range(m.max_makespan),repeat=2)
                   if min(st)==0 for lane in range(m.max_channels)]
        for s in schedules:
            sims=[{"model_id":mid(p),"probe_id":q.probe_id,
                   "simulation":_simulate(s,m,base,penalty,delay,channel,q,*p)}
                  for p in selected for q in contexts]
            if all(x["simulation"]["resource_budget_met"] and not x["simulation"]["collision"]
                   and all(conflict._dominates(design._option("revised",x["simulation"],m.basis_ref),
                                               o,keys) for o in kwargs["primary_options"]) for x in sims):
                r["redesigns"].append({"starts":list(s[0]),"lanes":list(s[1]),
                    "worst_makespan":max(x["simulation"]["makespan"] for x in sims),
                    "channels":len(set(s[1])),"predictions":sims})
        r["redesigns"]=[x for x in r["redesigns"] if not any(
            y["worst_makespan"]<=x["worst_makespan"] and y["channels"]<=x["channels"]
            and (y["worst_makespan"]<x["worst_makespan"] or y["channels"]<x["channels"])
            for y in r["redesigns"])]
        remaining=kwargs.get("experiment_budget",0)-sum(ps[o.probe_id].cost for o in train+hold)
        diagnostics=[]
        for q in ps.values():
            if q.cost>remaining:
                continue
            for s in schedules:
                # Do not repeat an already measured schedule/probe pair.
                if any(o.probe_id==q.probe_id and tuple(ds[o.design_id]["starts"])==s[0]
                       and tuple(ds[o.design_id]["lanes"])==s[1] for o in train+hold):
                    continue
                preds=[{"model_id":mid(p),"simulation":_simulate(s,m,base,penalty,delay,channel,q,*p)}
                       for p in selected]
                if not all(x["simulation"]["resource_budget_met"] for x in preds):
                    continue
                pairs=[{"models":[a["model_id"],b["model_id"]],"dimensions":d}
                       for a,b in combinations(preds,2)
                       if (d:=design._separated(a["simulation"],b["simulation"]))]
                if pairs:
                    diagnostics.append({"probe_id":q.probe_id,"cost":q.cost,"starts":list(s[0]),
                                        "lanes":list(s[1]),"separated_pairs":pairs,"predictions":preds})
        if diagnostics:
            r["diagnostic_proposal"]=min(diagnostics,key=lambda x:(-len(x["separated_pairs"]),
                      x["cost"],x["probe_id"],x["starts"],x["lanes"]))
            r["diagnostic_proposal"]["execution"]="SIMULATION_PROPOSAL_ONLY"
    except ValueError:
        r["unresolved"].append("METHOD_PREDICTION_UNREPRESENTABLE")
        r["redesigns"]=[]
        r["diagnostic_proposal"]=None
        return finish()
    r["status"]="BOUNDED_METHOD_EXTENSION_SUPPORTED"
    r["next_review"]="TEST_REDESIGN_WITH_NEW_EVIDENCE" if r["redesigns"] else "REVIEW_REMAINING_DESIGN_LIMITS"
    return finish()
