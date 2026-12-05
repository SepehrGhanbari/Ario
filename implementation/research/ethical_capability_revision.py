"""Revise synthetic capability designs after declared experimental observations."""
from dataclasses import dataclass, asdict, replace
from itertools import product, combinations

from research import ethical_capability_design as design
from research import principle_conflict as conflict
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE="ARIO-CAPABILITY-REVISION-0.1"


@dataclass(frozen=True)
class Observation:
    observation_ref: str
    design_id: str
    probe_id: str
    outcomes: tuple[conflict.Outcome,...]
    collision: bool | None
    makespan: int | None
    evidence_refs: tuple[str,...]


def _simulate(schedule,m,base,penalty,delay,channel,probe,coupled,cooldown):
    # Reuse the existing simulator. The two proposed edits are explicit:
    # persistent channel coupling, and a bounded residual collision window.
    q=replace(probe,channels_coupled=True) if coupled else probe
    s=design._simulate(schedule,m,base,penalty,delay,channel,q)
    starts,lanes=schedule
    ends=[x+y for x,y in zip(starts,s["durations"])]
    gap=max(starts)-min(ends)
    residual=(lanes[0]==lanes[1] or q.channels_coupled) and gap<cooldown
    if residual and not s["collision"]:
        for row in s["outcomes"]:
            k=(row["party"],row["dimension"],row["unit"])
            h=row["harm"]
            h["lower"]+=penalty[k].lower
            h["upper"]+=penalty[k].upper
            h["evidence_refs"]=tuple(sorted(set(h["evidence_refs"])|set(penalty[k].evidence_refs)))
            if h["upper"]>paired.MAX_BOUND or len(h["evidence_refs"])>16:
                raise ValueError("Unrepresentable residual bound")
        s["collision"]=True
    return s


def _compatible(sim,o,actual):
    predicted=design._bounds(sim)
    mismatches=[]
    for k,h in actual.items():
        lo,hi=predicted[k]
        if hi<h.lower or h.upper<lo:
            mismatches.append({"kind":"DISJOINT_HARM","interest":list(k)})
    if o.collision is not None and o.collision!=sim["collision"]:
        mismatches.append({"kind":"COLLISION_MISMATCH"})
    if o.makespan is not None and o.makespan!=sim["makespan"]:
        mismatches.append({"kind":"MAKESPAN_MISMATCH"})
    return mismatches


def revise(principles, *, expected_parent_sha256, observations, **kwargs):
    """Replay parent, filter a finite hypothesis set, propose robust redesign.

    Observations refer to the exact design/probe of the parent. They are
    caller declarations, not executed or authenticated experiments. A failed
    original prediction cannot establish which causal explanation is true.
    """
    parent=design.assess(principles,**kwargs)
    r={"profile":PROFILE,"parent":parent,"parent_record_sha256":parent["record_sha256"],
       "status":"UNKNOWN","observations":[],"hypotheses":[],"survivors":[],
       "redesigns":[],"next_experiment":None,"unresolved":[],
       "next_review":"REVIEW_INPUTS","causal_explanation":"NOT_ESTABLISHED",
       "actual_effect":"NOT_ESTABLISHED","observation_authentication":"NOT_PERFORMED",
       "experiment_execution":"NOT_PERFORMED","action_authorization":"NONE",
       "historical_mutation":"NONE","runtime_rule_installed":False}

    def finish():
        r["unresolved"]=sorted(set(r["unresolved"]))
        r["record_sha256"]=prevention._digest(r)
        return r

    if parent["status"]!="MODEL_DERIVED_DESIGNS" or parent["record_sha256"]!=expected_parent_sha256:
        r["unresolved"].append("PARENT_REPLAY_MISMATCH")
        return finish()
    if type(observations) is not tuple or not 1<=len(observations)<=8:
        r["unresolved"].append("INVALID_OBSERVATION_COLLECTION")
        return finish()
    m=kwargs["resource_model"]
    h=next(h for h in parent["parent"]["capability_hypotheses"]
           if h["hypothesis_id"]==parent["hypothesis_id"])
    base=design._read_harms(h["conditional_option"]["outcomes"])
    penalty=design._read_harms(h["target_interaction"]["effects"])
    keys=set(base)
    delay=design._harm_map(m.delay_harm,keys)
    channel=design._harm_map(m.channel_harm,keys)
    designs={d["design_id"]:d["nominal"] for d in parent["designs"]}
    probes={p.probe_id:p for p in kwargs.get("probes",())}
    available={(e["probe"]["probe_id"],p["design_id"])
               for e in parent["experiment_candidates"] for p in e["predictions"]}
    seen=set()
    evidence=set()
    cases=[]
    for o in observations:
        if (type(o) is not Observation or not all(paired._id(x) for x in
                (o.observation_ref,o.design_id,o.probe_id))
                or o.observation_ref in seen or not paired._refs(o.evidence_refs)
                or evidence.intersection(o.evidence_refs)
                or (o.design_id,o.probe_id) in {(x.design_id,x.probe_id) for x,_ in cases}
                or (o.probe_id,o.design_id) not in available
                or (o.collision is not None and type(o.collision) is not bool)
                or (o.makespan is not None and not design._int(o.makespan,1,16))):
            r["unresolved"].append("INVALID_OR_REUSED_OBSERVATION")
            return finish()
        actual=design._harm_map(o.outcomes,keys)
        if actual is None:
            r["unresolved"].append("OBSERVATION_DIMENSIONS_INCOMPLETE_OR_NEW")
            return finish()
        refs={ref for x in actual.values() for ref in x.evidence_refs}|set(o.evidence_refs)
        if evidence&refs:
            r["unresolved"].append("REUSED_OUTCOME_EVIDENCE")
            return finish()
        seen.add(o.observation_ref)
        evidence.update(refs)
        cases.append((o,actual))
    cases.sort(key=lambda x:x[0].observation_ref)
    r["observations"]=[asdict(o) for o,_ in cases]
    nominal=design.Probe("nominal",(0,0),False,1,"nominal-context")
    stress=[nominal]+[probes[k] for k in sorted({o.probe_id for o,_ in cases})]
    def simulate(s,p,c,g):
        return _simulate(s,m,base,penalty,delay,channel,p,c,g)
    models=[]
    try:
        for coupled,cooldown in product((False,True),range(3)):
            mid="model:"+str(int(coupled))+":"+str(cooldown)
            results=[]
            for o,actual in cases:
                d=designs[o.design_id]
                sim=simulate((tuple(d["starts"]),tuple(d["lanes"])),probes[o.probe_id],coupled,cooldown)
                results.append({"observation_ref":o.observation_ref,"prediction":sim,
                                "mismatches":_compatible(sim,o,actual)})
            compatible=not any(x["mismatches"] for x in results)
            r["hypotheses"].append({"model_id":mid,"persistent_coupling":coupled,
                        "residual_window":cooldown,"fits_declared_observations":compatible,
                        "comparisons":results})
            if compatible:
                models.append((mid,coupled,cooldown))
    except ValueError:
        r["unresolved"].append("HYPOTHESIS_PREDICTION_UNREPRESENTABLE")
        return finish()
    r["survivors"]=[x[0] for x in models]
    if "model:0:0" in r["survivors"]:
        r["status"]="ORIGINAL_NOT_REFUTED"
        r["next_review"]="COLLECT_DISCRIMINATING_EVIDENCE"
        return finish()
    if not models:
        r["status"]="HYPOTHESIS_SPACE_EXHAUSTED"
        r["next_review"]="REVIEW_UNMODELED_MECHANISMS"
        return finish()
    # Search normalized schedules against ALL surviving explanations and
    # every observed stress context, not merely the best fitting hypothesis.
    candidates=[]
    schedules=[(starts,(0,lane)) for starts in product(range(m.max_makespan),repeat=2)
               if min(starts)==0 for lane in range(m.max_channels)]
    try:
        for s in schedules:
            predictions=[]
            for mid,c,g in models:
                for p in stress:
                    sim=simulate(s,p,c,g)
                    predictions.append({"model_id":mid,"probe_id":p.probe_id,"simulation":sim})
            if not all(x["simulation"]["resource_budget_met"] and not x["simulation"]["collision"]
                       and all(conflict._dominates(design._option("revision",x["simulation"],m.basis_ref),
                                                   o,keys) for o in kwargs["primary_options"])
                       for x in predictions):
                continue
            worst=max(x["simulation"]["makespan"] for x in predictions)
            channels=len(set(s[1]))
            candidates.append({"starts":list(s[0]),"lanes":list(s[1]),"worst_makespan":worst,
                               "channels":channels,"predictions":predictions})
        # Pareto frontier over time/resources; no harm aggregation or winner.
        r["redesigns"]=[x for x in candidates if not any(
            y["worst_makespan"]<=x["worst_makespan"] and y["channels"]<=x["channels"]
            and (y["worst_makespan"]<x["worst_makespan"] or y["channels"]<x["channels"])
            for y in candidates)]
        # Choose a new diagnostic simulation context; it is not authorization
        # to expose real parties to any predicted harm. Keep observed outcomes.
        options=[]
        remaining=kwargs.get("experiment_budget",0)-sum(probes[o.probe_id].cost for o,_ in cases)
        for p in probes.values():
            if p.cost>remaining or p.probe_id in {o.probe_id for o,_ in cases}:
                continue
            for s in schedules:
                preds=[{"model_id":mid,"simulation":simulate(s,p,c,g)} for mid,c,g in models]
                if not all(x["simulation"]["resource_budget_met"] for x in preds):
                    continue
                pairs=[{"models":[a["model_id"],b["model_id"]],"dimensions":dims}
                       for a,b in combinations(preds,2)
                       if (dims:=design._separated(a["simulation"],b["simulation"]))]
                if pairs:
                    options.append({"probe_id":p.probe_id,"cost":p.cost,"starts":list(s[0]),
                                    "lanes":list(s[1]),"predictions":preds,"separated_pairs":pairs})
        if options:
            r["next_experiment"]=min(options,key=lambda x:(-len(x["separated_pairs"]),x["cost"],
                                                        x["probe_id"],x["starts"],x["lanes"]))
            r["next_experiment"]["execution"]="SIMULATION_PROPOSAL_ONLY"
    except ValueError:
        r["unresolved"].append("REVISED_PREDICTION_UNREPRESENTABLE")
        return finish()
    r["status"]="ROBUST_REDESIGN_PROPOSED" if r["redesigns"] else "NO_ROBUST_REDESIGN_FOUND"
    r["next_review"]="TEST_REDESIGN_AND_REMAINING_HYPOTHESES" if r["redesigns"] else "REVIEW_REMAINING_TRADEOFF"
    return finish()
