"""v0.51-values: causal relations among declared value indicators, research only.

Exact finite candidate SCMs, frozen synthetic experiments and controlled
contrasts. Indicator effects are not effects on moral value itself.
"""
from itertools import combinations,product
from fractions import Fraction as F
from copy import deepcopy
from predictive_revision import digest,model_record

SCHEMA="ARIO_208_VALUE_RELATIONS_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def law(m,roles,iv):
    return [[list(k),str(v)] for k,v in sorted(m.distribution(roles,iv).items())]
def parse(rows,n):
    if not isinstance(rows,list) or not rows:raise ValueError("Empty exact law")
    out={}
    for k,v in rows:
        if not isinstance(k,list) or len(k)!=n or any(type(b) is not int or b not in (0,1) for b in k) or type(v) is not str:raise ValueError("Malformed law")
        k=tuple(k);p=F(v)
        if k in out or p<=0:raise ValueError("Duplicate or nonpositive mass")
        out[k]=p
    if sum(out.values())!=1:raise ValueError("Non-normalized law")
    return [[list(k),str(v)] for k,v in sorted(out.items())]
def sign(v):return "reinforces" if v>0 else "weakens" if v<0 else "zero"
def prob(m,target,iv):return m.event_probability(target,1,iv)

def _profiles(m,roles,ctx):
    effects=[];interactions=[];blocked=[]
    for x,y in product(roles,repeat=2):
        if x==y:continue
        obs=[]
        for b in (0,1):
            try:obs.append(m.conditional_distribution((y,),{x:b}).get((1,),F(0)))
            except ValueError:obs.append(None)
        ds=[prob(m,y,{ctx:c,x:1})-prob(m,y,{ctx:c,x:0}) for c in (0,1)]
        effects.append({"source":x,"target":y,"observational_difference":str(obs[1]-obs[0]) if None not in obs else None,
                        "controlled_context_effects":[str(v) for v in ds],"signs":[sign(v) for v in ds],
                        "context_sensitive":ds[0]!=ds[1]})
        for z in roles:
            if z in (x,y):continue
            dd=[[prob(m,y,{ctx:c,x:1,z:b})-prob(m,y,{ctx:c,x:0,z:b}) for b in (0,1)] for c in (0,1)]
            if any(ds) and not any(v for pair in dd for v in pair):
                blocked.append({"source":x,"target":y,"clamped_indicator":z,
                    "effects_after_clamp":[[str(v) for v in pair] for pair in dd],
                    "meaning":"CONTROLLED_BLOCKING_PATTERN_NOT_NATURAL_MEDIATION"})
    for x,z in combinations(roles,2):
        for y in roles:
            if y in (x,z):continue
            contrasts=[]
            for c in (0,1):
                p=lambda a,b:prob(m,y,{ctx:c,x:a,z:b})
                contrasts.append(p(1,1)-p(1,0)-p(0,1)+p(0,0))
            if any(contrasts):
                interactions.append({"inputs":[x,z],"target":y,"factorial_interaction":[str(v) for v in contrasts],
                    "meaning":"DEPARTURE_FROM_ADDITIVITY_OF_INDICATOR_PROBABILITIES"})
    return {"effects":effects,"interactions":interactions,"controlled_blocking":blocked}

def study(models,roles,context,observed,*,allowed,budget,history=()):
    models=tuple(models);roles=tuple(roles);history=list(history)
    if not 2<=len(models)<=8 or len({m.model_id for m in models})!=len(models) or not 3<=len(roles)<=5 or len(set(roles))!=len(roles) or context in roles:
        raise ValueError("Model/role bound")
    if type(budget) is not int or not 0<=budget<=32 or not isinstance(allowed,list) or len(set(allowed))!=len(allowed) or not set(allowed)<=set((*roles,context)):
        raise ValueError("Invalid synthetic permission/budget")
    variables=(*roles,context)
    observed=parse(observed,len(variables))
    for m in models:
        m.validate()
        if len(m.endogenous_domains)>8 or len(m.exogenous_distribution)>64 or any(m.endogenous_domains.get(v)!=(0,1) for v in variables):
            raise ValueError("Binary SCM scope exceeded")
    roster=[{"id":m.model_id,"sha256":digest(model_record(m))} for m in models]
    retained=[m for m in models if law(m,variables,{})==observed]
    # Synthetic intervention inventory: context clamp plus one or two value
    # indicators. Each probe costs one unit, no empirical execution.
    probes=[]
    for n in (1,2):
        for xs in combinations(roles,n):
            if not set((*xs,context))<=set(allowed):continue
            for bs in product((0,1),repeat=n+1):
                iv=dict(zip((context,*xs),bs))
                probes.append({"id":digest(iv),"intervention":iv,"cost":1})
    probes.sort(key=lambda x:x["id"])
    used=set();refs=set();trace=[];proposed=None
    def choose(ms):
        if not ms or len(used)>=budget:return None
        ranked=[]
        for p in probes:
            if p["id"] in used:continue
            classes={}
            for m in ms:
                l=law(m,variables,p["intervention"])
                classes.setdefault(digest(l),[]).append(m.model_id)
            # Minimize worst surviving equivalence class; continue attempting
            # falsification even when only one model remains.
            ranked.append((max(map(len,classes.values())),-len(classes),p["id"],p))
        if not ranked:return None
        p=min(ranked,key=lambda x:x[:3])[3]
        return {**p,"predictions":[{"model":m.model_id,"law":law(m,variables,p["intervention"])} for m in ms],
                "purpose":"DISCRIMINATE" if len({digest(law(m,variables,p["intervention"])) for m in ms})>1 else "FALSIFICATION",
                "action_authorized":False}
    for item in history:
        proposed=choose(retained)
        if proposed is None or not isinstance(item,dict) or set(item)!={"probe_sha256","law","source_ref"} or item["probe_sha256"]!=digest(proposed):
            raise ValueError("Observation not bound to frozen next probe")
        ref=item["source_ref"]
        if type(ref) is not str or not ref.strip() or ref in refs:raise ValueError("Repeated/invalid observation reference")
        obs=parse(item["law"],len(variables))
        used.add(proposed["id"]);refs.add(ref)
        before=[m.model_id for m in retained]
        retained=[m for m in retained if law(m,variables,proposed["intervention"])==obs]
        trace.append({"probe":proposed,"observation":obs,"source_ref":ref,"before":before,"after":[m.model_id for m in retained]})
    proposed=choose(retained)
    profiles={m.model_id:_profiles(m,roles,context) for m in retained}
    relations=[]
    for x,y in product(roles,repeat=2):
        if x==y:continue
        matches=[next(e for e in p["effects"] if e["source"]==x and e["target"]==y) for p in profiles.values()]
        vals=sorted({tuple(e["controlled_context_effects"]) for e in matches})
        relations.append({"source":x,"target":y,"candidate_effect_vectors":[list(v) for v in vals],
                          "status":"UNIQUE_WITHIN_RETAINED_ROSTER" if len(vals)==1 else "AMBIGUOUS" if vals else "MODEL_CLASS_REFUTED",
                          "concept":"CONTEXT_REVERSAL" if len(vals)==1 and F(vals[0][0])*F(vals[0][1])<0 else
                                    "CONTEXT_DEPENDENT_EFFECT" if len(vals)==1 and vals[0][0]!=vals[0][1] else None})
    status="MODEL_CLASS_REFUTED" if not retained else "RETAINED_RIVALS" if len(retained)>1 else "ONE_MODEL_RETAINED_NOT_PROVEN"
    return wrap({"schema":SCHEMA,"roles":list(roles),"context":context,"roster":roster,"observed":observed,
                 "allowed":allowed,"budget":budget,"history":deepcopy(history),"trace":trace,"retained":[m.model_id for m in retained],
                 "profiles":profiles,"relations":relations,"next_probe":proposed,"status":status,
                 "scope":"EXACT_SYNTHETIC_BINARY_INDICATORS_DECLARED_SCM_ROSTER",
                 "roster_completeness":"UNVERIFIED","normative_validity":"NOT_ESTABLISHED","action_authorized":False})

def revise(models,previous,ph,observation):
    p=previous["record"]
    if previous["sha256"]!=ph or digest(p)!=ph or study(models,p["roles"],p["context"],p["observed"],allowed=p["allowed"],budget=p["budget"],history=p["history"])!=previous:
        raise ValueError("Prior study does not reproduce")
    return study(models,p["roles"],p["context"],p["observed"],allowed=p["allowed"],budget=p["budget"],history=p["history"]+[observation])
