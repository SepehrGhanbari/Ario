"""Construct and discriminate synthetic implementations of a missing capability.

Only a caller-declared two-component shared-resource interference model is
supported. Scheduling here is an abstract implementation grammar, not a claim
that an arbitrary ethical interaction is resource contention.
"""
from dataclasses import asdict, dataclass
from itertools import product, combinations

from research import ethical_reframing as reframing
from research import principle_conflict as conflict
from research import action_omission_review as paired
from research import recurrence_prevention as prevention

PROFILE="ARIO-ETHICAL-CAPABILITY-DESIGN-0.1"


@dataclass(frozen=True)
class ResourceModel:
    task_factors: tuple[str,str]
    durations: tuple[int,int]
    max_makespan: int
    max_channels: int
    delay_harm: tuple[conflict.Outcome,...]
    channel_harm: tuple[conflict.Outcome,...]
    basis_ref: str


@dataclass(frozen=True)
class Probe:
    probe_id: str
    duration_delta: tuple[int,int]
    channels_coupled: bool
    cost: int
    basis_ref: str


def _int(v,lo,hi):
    return type(v) is int and lo<=v<=hi


def _harm_map(rows,keys):
    if (type(rows) is not tuple or len(rows)!=len(keys)
            or not all(type(r) is conflict.Outcome
                       and all(paired._id(v) for v in conflict._key(r))
                       and r.harm is not None and paired._harm(r.harm) for r in rows)):
        return None
    m={conflict._key(r):r.harm for r in rows}
    return m if set(m)==keys and len(m)==len(rows) else None


def _read_harms(rows):
    return {(r["party"],r["dimension"],r["unit"]):
            paired.Harm(r["harm"]["lower"],r["harm"]["upper"],tuple(r["harm"]["evidence_refs"]))
            for r in rows}


def _probe(p):
    return (type(p) is Probe and paired._id(p.probe_id) and paired._id(p.basis_ref)
            and type(p.duration_delta) is tuple and len(p.duration_delta)==2
            and all(_int(x,0,4) for x in p.duration_delta)
            and type(p.channels_coupled) is bool and _int(p.cost,1,100)
            and (any(p.duration_delta) or p.channels_coupled))


def _simulate(schedule,model,base,penalty,delay,channel,probe=None):
    starts,lanes=schedule
    delta=(0,0) if probe is None else probe.duration_delta
    durations=tuple(x+y for x,y in zip(model.durations,delta))
    ends=tuple(x+y for x,y in zip(starts,durations))
    overlap=max(starts)<min(ends)
    collision=overlap and (lanes[0]==lanes[1] or (probe is not None and probe.channels_coupled))
    makespan=max(ends)
    # Additional time is relative to simultaneous execution at this load.
    extra_time=makespan-max(durations)
    channels=len(set(lanes))
    harms={}
    for k,h in sorted(base.items()):
        terms=((h,1),(penalty[k],int(collision)),(delay[k],extra_time),(channel[k],channels-1))
        lo=sum(x.lower*n for x,n in terms)
        hi=sum(x.upper*n for x,n in terms)
        refs={model.basis_ref}
        if probe is not None:
            refs.add(probe.basis_ref)
        refs.update(ref for x,n in terms if n for ref in x.evidence_refs)
        if hi>paired.MAX_BOUND or len(refs)>16:
            raise ValueError("Unrepresentable simulation bound")
        harms[k]=paired.Harm(lo,hi,tuple(sorted(refs)))
    return {"starts":list(starts),"lanes":list(lanes),"durations":list(durations),
            "collision":collision,"makespan":makespan,"channels":channels,
            "resource_budget_met":makespan<=model.max_makespan and channels<=model.max_channels,
            "outcomes":[asdict(conflict.Outcome(*k,h)) for k,h in harms.items()]}


def _bounds(sim):
    return {k:(h.lower,h.upper) for k,h in _read_harms(sim["outcomes"]).items()}


def _option(oid,sim,ref):
    return conflict.Option(oid,tuple(conflict.Outcome(*k,h)
        for k,h in sorted(_read_harms(sim["outcomes"]).items())),
        "UNKNOWN","UNKNOWN",(ref,))


def _separated(a,b):
    x,y=_bounds(a),_bounds(b)
    return [list(k) for k in sorted(x) if x[k][1]<y[k][0] or y[k][1]<x[k][0]]


def assess(principles, *, scope, features, decision_ref, horizon_ref,
           primary_options, primary_assignments, model, hypothesis_id,
           resource_model, probes=(), experiment_budget=0, coverage_complete=False):
    parent=reframing.assess(principles,scope=scope,features=features,decision_ref=decision_ref,
        horizon_ref=horizon_ref,primary_options=primary_options,
        primary_assignments=primary_assignments,model=model,coverage_complete=coverage_complete)
    r={"profile":PROFILE,"parent":parent,"parent_record_sha256":parent["record_sha256"],
       "status":"UNKNOWN","resource_model":None,"hypothesis_id":hypothesis_id if paired._id(hypothesis_id) else None,
       "baseline_simulation":None,"enumerated_schedules":0,"designs":[],"rejected_counts":{},
       "experiment_candidates":[],"selected_experiment":None,"unresolved":[],
       "next_review":"REVIEW_INPUTS","mechanism_mapping":"CALLER_DECLARED",
       "actual_capability_exists":"NOT_ESTABLISHED","empirical_effect":"NOT_ESTABLISHED",
       "action_authorization":"NONE","experiment_execution":"NOT_PERFORMED",
       "runtime_rule_installed":False,"historical_mutation":"NONE"}

    def finish():
        r["unresolved"]=sorted(set(r["unresolved"]))
        r["record_sha256"]=prevention._digest(r)
        return r

    hs=[h for h in parent["capability_hypotheses"] if h["hypothesis_id"]==hypothesis_id]
    if parent["status"]!="MISSING_CAPABILITY_HYPOTHESES" or len(hs)!=1:
        r["unresolved"].append("CAPABILITY_HYPOTHESIS_NOT_ESTABLISHED")
        return finish()
    h=hs[0]
    m=resource_model
    factors={x[0] for x in h["target_interaction"]["when"]}
    if (type(m) is not ResourceModel or type(m.task_factors) is not tuple
            or len(m.task_factors)!=2 or not all(paired._id(x) for x in m.task_factors)
            or len(set(m.task_factors))!=2 or set(m.task_factors)!=factors
            or type(m.durations) is not tuple or len(m.durations)!=2
            or not all(_int(x,1,4) for x in m.durations)
            or not _int(m.max_makespan,1,8) or not _int(m.max_channels,1,2)
            or not paired._id(m.basis_ref) or not _int(experiment_budget,0,100)
            or type(probes) is not tuple or len(probes)>8 or not all(_probe(p) for p in probes)
            or len({p.probe_id for p in probes})!=len(probes)):
        r["unresolved"].append("INVALID_OR_UNSUPPORTED_RESOURCE_MODEL")
        return finish()
    base=_read_harms(h["conditional_option"]["outcomes"])
    penalty=_read_harms(h["target_interaction"]["effects"])
    keys=set(base)
    delay=_harm_map(m.delay_harm,keys)
    channel=_harm_map(m.channel_harm,keys)
    if set(penalty)!=keys or delay is None or channel is None:
        r["unresolved"].append("INCOMPLETE_RESOURCE_HARM_DIMENSIONS")
        return finish()
    r["resource_model"]=asdict(m)
    absent=h["required_test"]["compare_assignments"][0]
    factor_name=h["factor"]["name"]
    original={k:v for k,v in absent.items() if k!=factor_name}
    generated=[g for g in parent["parent"]["generated"] if g["assignment"]==original]
    if len(generated)!=1:
        r["unresolved"].append("ORIGINAL_ASSIGNMENT_NOT_ESTABLISHED")
        return finish()
    try:
        baseline=_simulate(((0,0),(0,0)),m,base,penalty,delay,channel)
    except ValueError:
        r["unresolved"].append("BASELINE_UNREPRESENTABLE")
        return finish()
    old=_read_harms(generated[0]["option"]["outcomes"])
    if _bounds(baseline)!={k:(v.lower,v.upper) for k,v in old.items()}:
        r["unresolved"].append("BASELINE_MODEL_MISMATCH")
        return finish()
    r["baseline_simulation"]=baseline
    # Enumerate new timing and lane assignments rather than supply complete
    # candidate designs. Normalize one start to zero and lane 0 for task 1.
    # Distinct design families preserve distinct mechanisms, not just scores.
    groups={}
    rejects={"COLLISION":0,"RESOURCE_BUDGET":0,"HARM_BUDGET":0,"UNREPRESENTABLE":0}
    for starts in product(range(m.max_makespan),repeat=2):
        if min(starts)!=0:
            continue
        for second_lane in range(m.max_channels):
            lanes=(0,second_lane)
            r["enumerated_schedules"]+=1
            try:
                sim=_simulate((starts,lanes),m,base,penalty,delay,channel)
            except ValueError:
                rejects["UNREPRESENTABLE"]+=1
                continue
            if sim["collision"]:
                rejects["COLLISION"]+=1
                continue
            if not sim["resource_budget_met"]:
                rejects["RESOURCE_BUDGET"]+=1
                continue
            candidate=_option("candidate",sim,m.basis_ref)
            if not all(conflict._dominates(candidate,p,keys) for p in primary_options):
                rejects["HARM_BUDGET"]+=1
                continue
            overlap=max(starts)<min(x+y for x,y in zip(starts,m.durations))
            family=("SPATIAL_ISOLATION" if second_lane and overlap else
                    "HYBRID_ISOLATION_AND_SEPARATION" if second_lane else "TEMPORAL_SEPARATION")
            groups.setdefault(family,[]).append(sim)
    r["rejected_counts"]=rejects
    # Keep a bounded minimal-time representative per family; tie-break by
    # resource count and lexicographic start, not by an aggregate moral score.
    for family,simulations in sorted(groups.items()):
        sim=min(simulations,key=lambda s:(s["makespan"],s["channels"],s["starts"],s["lanes"]))
        oid="design:"+prevention._digest([family,sim["starts"],sim["lanes"]])
        candidate=_option(oid,sim,m.basis_ref)
        r["designs"].append({"design_id":oid,"mechanism":family,"nominal":sim,
            "conditional_comparisons":[conflict._pair(candidate,p,decision_ref,horizon_ref,True)
                                       for p in primary_options],
            "feasibility":"UNKNOWN","permission":"UNKNOWN",
            "family_qualifying_schedule_count":len(simulations)})
    if not r["designs"]:
        r["status"]="NO_MODEL_DERIVED_DESIGN"
        r["next_review"]="INVESTIGATE_RESOURCE_MODEL_OR_OTHER_MECHANISMS"
        return finish()
    for probe in sorted(probes,key=lambda p:p.probe_id):
        predictions=[]
        try:
            for d in r["designs"]:
                nominal=d["nominal"]
                sim=_simulate((tuple(nominal["starts"]),tuple(nominal["lanes"])),
                              m,base,penalty,delay,channel,probe)
                predictions.append({"design_id":d["design_id"],"simulation":sim})
        except ValueError:
            r["unresolved"].append("PROBE_UNREPRESENTABLE:"+probe.probe_id)
            continue
        separated=[]
        for a,b in combinations(predictions,2):
            dims=_separated(a["simulation"],b["simulation"])
            if dims:
                separated.append({"design_ids":[a["design_id"],b["design_id"]],
                                  "disjoint_harm_dimensions":dims})
        r["experiment_candidates"].append({"probe":asdict(probe),"predictions":predictions,
            "separated_pairs":separated,"within_budget":probe.cost<=experiment_budget,
            "proposed_only":True})
    eligible=[e for e in r["experiment_candidates"] if e["within_budget"] and e["separated_pairs"]
              and all(p["simulation"]["resource_budget_met"] for p in e["predictions"])]
    if eligible:
        selected=min(eligible,key=lambda e:(-len(e["separated_pairs"]),e["probe"]["cost"],e["probe"]["probe_id"]))
        r["selected_experiment"]={"probe_id":selected["probe"]["probe_id"],
              "cost":selected["probe"]["cost"],"separated_pairs":selected["separated_pairs"],
              "measure_all_dimensions":[list(k) for k in sorted(keys)],
              "test_new_collateral_dimensions":True,
              "reject_design_if_harm_exceeds_primary_targets":True,
              "execution":"NOT_AUTHORIZED"}
    r["status"]="MODEL_DERIVED_DESIGNS"
    r["next_review"]=("TEST_COMPETING_MECHANISMS" if r["selected_experiment"]
                       else "REQUEST_DISCRIMINATING_EVIDENCE")
    return finish()
