"""Relational analogy as a source of design hypotheses, not evidence transfer."""
from dataclasses import dataclass, asdict
from itertools import permutations

from research import ethical_capability_design as design
from research import principle_conflict as conflict
from research import recurrence_prevention as prevention
from research import action_omission_review as paired

PROFILE="ARIO-RELATIONAL-INTUITION-0.1"
MAX_NODES=7


@dataclass(frozen=True)
class Structure:
    domain_id: str
    nodes: tuple[tuple[str,str], ...]  # local name, abstract role
    relations: tuple[tuple[str,str,str], ...]  # subject, relation, object
    basis_ref: str


def _structure(s, tasks):
    if (type(s) is not Structure or not paired._id(s.domain_id)
            or not paired._id(s.basis_ref) or type(s.nodes) is not tuple
            or not 3<=len(s.nodes)<=MAX_NODES
            or not all(type(x) is tuple and len(x)==2 and all(paired._id(y) for y in x)
                       for x in s.nodes)
            or len({x[0] for x in s.nodes})!=len(s.nodes)
            or type(s.relations) is not tuple or not 2<=len(s.relations)<=24
            or not all(type(x) is tuple and len(x)==3 and all(paired._id(y) for y in x)
                       for x in s.relations)
            or len(set(s.relations))!=len(s.relations)):
        return None
    roles=dict(s.nodes)
    if {k for k,v in roles.items() if v=="ACTIVITY"}!=set(tasks):
        return None
    if any(a not in roles or b not in roles or a==b for a,_,b in s.relations):
        return None
    # Require connected relations and a shared declared resource; merely
    # sharing two task labels or unrelated disconnected edges is insufficient.
    reached={tasks[0]}
    while True:
        old=set(reached)
        for a,_,b in s.relations:
            if a in reached or b in reached:
                reached.update((a,b))
        if reached==old:
            break
    shared={b for a,p,b in s.relations if a==tasks[0] and p=="USES_RESOURCE"} & {
            b for a,p,b in s.relations if a==tasks[1] and p=="USES_RESOURCE"}
    if reached!=set(roles) or not any(roles[b]=="RESOURCE" for b in shared):
        return None
    return roles


def _map_relations(source,target,sr,tr):
    names=sorted(sr)
    targets=sorted(tr)
    target_edges=set(target.relations)
    matches=[]
    for values in permutations(targets,len(names)):
        if any(sr[k]!=tr[v] for k,v in zip(names,values)):
            continue
        m=dict(zip(names,values))
        translated={(m[a],p,m[b]) for a,p,b in source.relations}
        matches.append({"mapping":m,"matched_relations":[list(x) for x in sorted(translated&target_edges)],
            "missing_relations":[list(x) for x in sorted(translated-target_edges)],
            "additional_target_relations":[list(x) for x in sorted(target_edges-translated)]})
    if not matches:
        return []
    maximum=max(len(x["matched_relations"]) for x in matches)
    return [x for x in matches if len(x["matched_relations"])==maximum]


def _adapt(nominal,source_tasks,target_tasks,mapping,durations):
    starts=nominal["starts"]
    lanes=nominal["lanes"]
    old_duration=nominal["durations"]
    by_target={mapping[k]:i for i,k in enumerate(source_tasks)}
    order=[by_target[k] for k in target_tasks]
    target_duration={i:durations[j] for j,i in enumerate(order)}
    new=list(starts)
    # Preserve the earlier/later relation and nonnegative clearance,
    # rather than copying the source's absolute times.
    earlier,later=sorted(range(2),key=lambda i:(starts[i],i))
    gap=starts[later]-starts[earlier]-old_duration[earlier]
    if gap>=0:
        new[earlier]=0
        new[later]=target_duration[earlier]+gap
    elif starts[earlier]==starts[later]:
        new=[0,0]
    else:
        # Preserve overlapping start offset only as a hypothesis; the
        # destination simulation may reject it.
        new[earlier]=0
        new[later]=starts[later]-starts[earlier]
    # Normalize lane names; lane identity is not transferred.
    ordered_lanes=[lanes[i] for i in order]
    normalized=(0,int(ordered_lanes[0]!=ordered_lanes[1]))
    return tuple(new[i] for i in order),normalized


def assess(source_principles,target_principles,*,source_inputs,target_inputs,
           source_structure,target_structure,expected_source_sha256):
    """Replay source and target, infer role mapping and adapt source plans.

    Inputs are trusted local synthetic declarations. Structural labels and
    target effect model are supplied, not inferred from natural language.
    The target exhaustive design report is a comparator, not a claimed
    search-speed improvement. Every mapping tied for best match is retained.
    """
    r={"profile":PROFILE,"source_report":None,"target_report":None,
       "source_structure":None,"target_structure":None,"mappings":[],
       "transfers":[],"supported_transfers":[],"unresolved":[],"status":"UNKNOWN",
       "next_review":"REVIEW_INPUTS","actual_causal_effect":"NOT_ESTABLISHED",
       "empirical_transfer":"NOT_ESTABLISHED","independent_validation":"NOT_ESTABLISHED",
       "action_authorization":"NONE","historical_mutation":"NONE",
       "runtime_rule_installed":False}

    def finish():
        r["unresolved"]=sorted(set(r["unresolved"]))
        r["record_sha256"]=prevention._digest(r)
        return r

    if type(source_inputs) is not dict or type(target_inputs) is not dict:
        r["unresolved"].append("INVALID_MODEL_INPUT")
        return finish()
    try:
        src=design.assess(source_principles,**source_inputs)
        dst=design.assess(target_principles,**target_inputs)
    except (TypeError,ValueError,KeyError,AttributeError):
        r["unresolved"].append("INVALID_MODEL_INPUT")
        return finish()
    r["source_report"],r["target_report"]=src,dst
    if src["status"]!="MODEL_DERIVED_DESIGNS" or src["record_sha256"]!=expected_source_sha256:
        r["unresolved"].append("SOURCE_REPLAY_MISMATCH")
        return finish()
    if dst["status"] not in ("MODEL_DERIVED_DESIGNS","NO_MODEL_DERIVED_DESIGN"):
        r["unresolved"].append("TARGET_MODEL_NOT_ESTABLISHED")
        return finish()
    sm,tm=source_inputs["resource_model"],target_inputs["resource_model"]
    sr=_structure(source_structure,sm.task_factors)
    tr=_structure(target_structure,tm.task_factors)
    if sr is None or tr is None or source_structure.domain_id==target_structure.domain_id:
        r["unresolved"].append("INVALID_OR_SAME_DOMAIN_STRUCTURE")
        return finish()
    r["source_structure"],r["target_structure"]=asdict(source_structure),asdict(target_structure)
    if len(sr)!=len(tr):
        r["status"]="NO_BOUNDED_ROLE_MAPPING"
        r["next_review"]="INVESTIGATE_MISSING_OR_ADDITIONAL_ROLES"
        return finish()
    maps=_map_relations(source_structure,target_structure,sr,tr)
    if not maps:
        r["status"]="NO_BOUNDED_ROLE_MAPPING"
        r["next_review"]="INVESTIGATE_MISSING_OR_ADDITIONAL_ROLES"
        return finish()
    # Never choose an arbitrary mapping silently if relationally ambiguous.
    r["mappings"]=maps
    h=next(h for h in dst["parent"]["capability_hypotheses"]
           if h["hypothesis_id"]==dst["hypothesis_id"])
    base=design._read_harms(h["conditional_option"]["outcomes"])
    penalty=design._read_harms(h["target_interaction"]["effects"])
    keys=set(base)
    delay=design._harm_map(tm.delay_harm,keys)
    channel=design._harm_map(tm.channel_harm,keys)
    probes=target_inputs.get("probes",())
    # Separate nominal and all declared target stress tests; no source harm
    # estimate is copied into the destination.
    contexts=[("NOMINAL",None)]+[(p.probe_id,p) for p in sorted(probes,key=lambda p:p.probe_id)]
    for mapping in maps:
        exact=not (mapping["missing_relations"] or mapping["additional_target_relations"])
        if not exact:
            continue
        for d in src["designs"]:
            schedule=_adapt(d["nominal"],sm.task_factors,tm.task_factors,
                            mapping["mapping"],tm.durations)
            tid="transfer:"+prevention._digest([d["design_id"],mapping["mapping"],schedule])
            entry={"transfer_id":tid,"source_design_id":d["design_id"],"source_mechanism":d["mechanism"],
                   "mapping":mapping["mapping"],"target_starts":list(schedule[0]),
                   "target_lanes":list(schedule[1]),"checks":[],"disposition":"UNKNOWN"}
            try:
                for pid,p in contexts:
                    sim=design._simulate(schedule,tm,base,penalty,delay,channel,p)
                    candidate=design._option(tid,sim,tm.basis_ref)
                    fits=(sim["resource_budget_met"] and not sim["collision"]
                          and all(conflict._dominates(candidate,o,keys)
                                  for o in target_inputs["primary_options"]))
                    entry["checks"].append({"context":pid,"simulation":sim,"model_bounds_met":fits})
            except ValueError:
                entry["disposition"]="UNREPRESENTABLE_TARGET_PREDICTION"
                r["transfers"].append(entry)
                continue
            if all(x["model_bounds_met"] for x in entry["checks"]):
                entry["disposition"]="TARGET_MODEL_COMPATIBLE_HYPOTHESIS"
                r["supported_transfers"].append(tid)
            else:
                entry["disposition"]="TARGET_MODEL_COUNTEREXAMPLE"
            r["transfers"].append(entry)
    if r["supported_transfers"]:
        r["status"]="ANALOGICAL_HYPOTHESES_SUPPORTED_IN_TARGET_MODEL"
        r["next_review"]="TEST_TARGET_HYPOTHESES_WITH_FRESH_EVIDENCE"
    elif r["transfers"]:
        r["status"]="ANALOGY_NOT_SUFFICIENT_FOR_TARGET"
        r["next_review"]="REVISE_TRANSFER_OR_TARGET_MODEL"
    else:
        r["status"]="PARTIAL_STRUCTURE_MATCH_ONLY"
        r["next_review"]="INVESTIGATE_RELATIONAL_DIFFERENCES"
    return finish()
