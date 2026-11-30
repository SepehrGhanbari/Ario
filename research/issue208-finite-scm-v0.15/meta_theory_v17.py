"""Bounded meta-theory induction from retained concept profiles.

A theory maps a declared binary context feature to a retained concept.
Natural context data cannot by itself identify a causal regime selector.
Controlled probes compare whole exact synthetic discrimination profiles.
"""
from itertools import product
from fractions import Fraction as F
from concept_revision_v16 import SCHEMA as REGISTRY_SCHEMA, grid
from concept_transfer import _roles, _mapping
from experiment_design import tv, nonnegative
from predictive_revision import digest, model_record

SCHEMA = "ARIO_208_META_THEORY_V1"

def _features(features):
    f = tuple(features)
    if not 1 <= len(f) <= 4 or any(type(x) is not str or not x for x in f) or len(set(f)) != len(f):
        raise ValueError("One to four unique context features")
    return tuple(sorted(f))

def _bits(bits, n):
    b = tuple(bits)
    if len(b) != n or any(type(x) is not int or x not in (0,1) for x in b):
        raise ValueError("Invalid binary setting")
    return b

def _labels(labels, n):
    v = tuple(labels)
    if len(v) != n or any(type(x) is not bool for x in v):
        raise ValueError("Invalid discrimination profile")
    return v

def measure(task_id, models, roles, mapping, query, features, binding, setting=None):
    """Exact SCM oracle, deliberately separate from theory and probe planning.

    Natural features must be deterministic in both rivals and remain fixed
    under all role interventions. Otherwise a natural context is not defined.
    Controlled probes set all declared context features surgically.
    """
    roles = _roles(roles)
    features = _features(features)
    _mapping(roles, mapping, query)
    if set(binding) != set(features) or len(set(binding.values())) != len(features) or set(binding.values()) & ({query} | set(mapping.values())):
        raise ValueError("Invalid context binding")
    if type(task_id) is not str or not task_id:
        raise ValueError("Task identity required")
    models = tuple(models)
    if len(models) != 2 or models[0].model_id == models[1].model_id:
        raise ValueError("Two distinct models required")
    for m in models:
        m.validate()
        if len(m.exogenous_distribution)>64 or len(m.endogenous_domains)>12:
            raise ValueError("SCM exceeds scope")
        if any(m.endogenous_domains.get(v)!=(0,1) for v in (*binding.values(), *mapping.values(), query)):
            raise ValueError("Binary endogenous variables required")
    labels, contrasts = [], []
    context_vars = tuple(binding[f] for f in features)
    context_bits = None if setting is None else _bits(setting,len(features))
    for b in grid(roles):
        iv = {mapping[r]:1 for r,x in zip(roles,b) if x}
        if setting is None:
            for m in models:
                law=m.distribution(context_vars,iv)
                support=[k for k,p in law.items() if p>0]
                if len(support)!=1 or (context_bits is not None and support[0]!=context_bits):
                    raise ValueError("Nonconstant or divergent natural context")
                context_bits=support[0]
        else:
            iv.update(zip(context_vars,context_bits))
        d=tv(*(m.distribution((query,),iv) for m in models))
        labels.append(d>0)
        contrasts.append(str(d))
    return {"task_id":task_id, "features":list(features), "setting":list(context_bits),
            "roles":list(roles), "labels":labels,"tv":contrasts,
            "kind":"NATURAL" if setting is None else "CONTROLLED",
            "role_binding":dict(mapping), "context_binding":dict(binding),"query":query,
            "model_digests":[digest(model_record(m)) for m in models]}

def fit(registry, expected_registry_digest, features, evidence):
    """Enumerate constant and single-feature regime maps; retain every exact fit."""
    r=registry["record"]
    if r["schema"]!=REGISTRY_SCHEMA or digest(r)!=expected_registry_digest or registry["sha256"]!=expected_registry_digest:
        raise ValueError("Registry mismatch")
    roles=_roles(r["roles"]); features=_features(features)
    profiles={c["id"]:tuple(c["labels"]) for c in r["concepts"]}
    if len(profiles)!=2 or len(set(profiles.values()))!=2:
        raise ValueError("Exactly two distinct retained concepts required")
    evidence=tuple(evidence)
    if not 2<=len(evidence)<=32 or len({e["task_id"] for e in evidence})!=len(evidence):
        raise ValueError("Two to 32 distinct context evidence tasks required")
    examples=[]
    for e in evidence:
        if tuple(e["features"])!=features or tuple(e["roles"])!=roles or e["kind"]!="NATURAL":
            raise ValueError("Invalid natural evidence")
        b=_bits(e["setting"],len(features))
        labels=_labels(e["labels"],len(grid(roles)))
        values=tuple(F(x) for x in e["tv"])
        if len(values)!=len(labels) or any(not 0<=x<=1 or (x>0)!=y for x,y in zip(values,labels)):
            raise ValueError("Contradictory contrast evidence")
        match=[k for k,v in profiles.items() if v==labels]
        if not match:
            return {"status":"PROFILE_OUTSIDE_RETAINED_CONCEPTS","theory":None,"action_authorized":False}
        examples.append((b,match[0]))
    ids=sorted(profiles)
    candidates=[]
    for f in (None,*features):
        pairs=[(i,i) for i in ids] if f is None else [(ids[0],ids[1]),(ids[1],ids[0])]
        for a,b in pairs:
            if all((a if f is None or x[features.index(f)]==0 else b)==y for x,y in examples):
                rule={"feature":f,"at_zero":a,"at_one":b}
                candidates.append({**rule,"id":digest(rule)})
    if not candidates:
        return {"status":"NO_EXACT_META_THEORY_IN_GRAMMAR","theory":None,"action_authorized":False}
    record={"schema":SCHEMA,"registry_sha256":expected_registry_digest,
            "features":list(features),"roles":list(roles),
            "profiles":{k:list(v) for k,v in sorted(profiles.items())},
            "candidates":candidates,"evidence":sorted(evidence,key=lambda x:x["task_id"]),
            "grammar_size":2+2*len(features),"completeness":"UNVERIFIED",
            "causal_status":"NATURAL_ASSOCIATION_ONLY","action_authorized":False}
    return {"status":"META_THEORY_CANDIDATES","theory":record,"sha256":digest(record),"action_authorized":False}

def prediction(candidate, features, b):
    return candidate["at_zero"] if candidate["feature"] is None or b[features.index(candidate["feature"])]==0 else candidate["at_one"]

def plan(theory, expected_digest, task_id, binding, *, permissions, probe_cost, probe_harm, cost_budget, harm_budget, history=()):
    """Freeze a controlled complete-context probe; no target SCM or laws here.

    One probe means an entire exact role-profile evaluation, not one sample.
    Every feature must be permitted for the joint intervention.
    """
    r=theory["theory"]
    if r["schema"]!=SCHEMA or digest(r)!=expected_digest or theory["sha256"]!=expected_digest:
        raise ValueError("Theory digest mismatch")
    features=_features(r["features"])
    if type(task_id) is not str or not task_id or task_id in {e["task_id"] for e in r["evidence"]}:
        raise ValueError("Fresh task ID required")
    if set(binding)!=set(features) or len(set(binding.values()))!=len(features) or any(type(v) is not str or not v for v in binding.values()):
        raise ValueError("Invalid target context binding")
    if not set(permissions)<=set(features):
        raise ValueError("Unknown permission")
    pc,ph,cb,hb=map(nonnegative,(probe_cost,probe_harm,cost_budget,harm_budget))
    points=grid(features); seen=set(); candidates=list(r["candidates"]); trace=[]
    nlabels=len(grid(r["roles"]))
    def choose():
        if not candidates or set(permissions)!=set(features) or (len(seen)+1)*pc>cb or (len(seen)+1)*ph>hb:
            return None
        options=[]
        for b in points:
            if b in seen:continue
            counts={}
            for c in candidates:
                k=prediction(c,features,b);counts[k]=counts.get(k,0)+1
            split=len(candidates)-max(counts.values())
            options.append((-split,b,counts))
        if not options:return None
        neg,b,counts=min(options,key=lambda x:(x[0],x[1]))
        return {"setting":list(b),"do":[[binding[f],x] for f,x in zip(features,b)],
                "predicted_concepts":counts,"split":-neg,"cost":str(pc),"harm":str(ph)}
    for e in history:
        p=choose()
        if p is None or e["setting"]!=p["setting"]:
            raise ValueError("Unexpected probe history")
        b=_bits(e["setting"],len(features)); labels=_labels(e["labels"],nlabels)
        matches={k for k,v in r["profiles"].items() if tuple(v)==labels}
        seen.add(b)
        candidates=[c for c in candidates if prediction(c,features,b) in matches]
        trace.append({"probe":p,"labels":list(labels),"remaining":[c["id"] for c in candidates]})
    p=choose()
    if not candidates:status="OUTSIDE_META_THEORY_GRAMMAR_OR_CONCEPT_ROSTER"
    elif len(seen)==len(points):status="EXACT_CONTROLLED_PROFILE_MATCH_WITHIN_TASK"
    elif p is not None:status="THEORY_DISCRIMINATION_PROBE" if len(candidates)>1 else "THEORY_FALSIFICATION_PROBE"
    elif len(candidates)==1:status="PROVISIONAL_SELECTOR_WITHIN_ROSTER"
    else:status="SELECTOR_UNRESOLVED"
    record={"theory_sha256":expected_digest,"task_id":task_id,"binding":dict(binding),
            "permissions":sorted(set(permissions)),"probe_cost":str(pc),"probe_harm":str(ph),
            "cost_budget":str(cb),"harm_budget":str(hb),
            "trace":trace,"next_probe":p,"remaining":candidates,"status":status,
            "coverage":[len(seen),len(points)],"spent_cost":str(len(seen)*pc),
            "spent_harm":str(len(seen)*ph),"causal_status":"CONDITIONAL_SYNTHETIC_INTERVENTION_ONLY",
            "completeness":"UNVERIFIED","action_authorized":False}
    return {"record":record,"sha256":digest(record)}
