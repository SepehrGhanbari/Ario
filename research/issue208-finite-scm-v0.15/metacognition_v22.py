"""v0.22: contextual metacognitive routing learned from actual v0.21 rollouts.

Public task metadata is supplied, not inferred from hidden target labels.
Utilities are declared synthetic preferences, not universal cognition metrics.
"""
from fractions import Fraction as F
from method_evolution_v21 import _checked,plan
from method_synthesis_v20 import _records
from concept_revision_v16 import profile
from predictive_revision import digest

SCHEMA="ARIO_208_METACOGNITION_V1"
# Each strategy is a real existing inference policy plus a probe cap.
STRATEGIES={"fast":("parent_only",3),"expanded":("child_only",4),
            "adaptive":("portfolio",4),"deep":("degree_two",11),
            "empirical":("unrestricted",16)}
FEATURES=("source_family","protocol_revision")

def _context(meta):
    if set(meta)!=set(FEATURES) or any(type(v) is not str or not v or len(v)>64 for v in meta.values()):
        raise ValueError("Two declared public categorical features required")
    return tuple(meta[k] for k in FEATURES)

def _budget(b,n):
    if type(b) is not int or not 0<=b<=n:raise ValueError("Invalid budget")
    return b

def _utility(score):
    # Wrong predictions cost more than abstention; measured rows are not
    # counted as free successes. All correct outputs earn one, probes cost 2.
    return F(score["correct"]-4*score["wrong"]-2*score["probes"])

def _roll(e,h,task,name,budget):
    r=_checked(e,h);roles=tuple(r["roles"]);n=1<<len(roles)
    cap=_budget(budget,n)
    y=profile(task,roles)
    if name=="abstain":
        return {"correct":0,"wrong":0,"abstained":n,"probes":0,"complete":0,"unseen_correct":0,
                "contradicted":False,"forecast":None}
    policy,c=STRATEGIES[name]
    if c>cap or c>n:raise ValueError("Ineligible strategy")
    hist=[]
    while True:
        q=plan(e,h,task["task_id"],budget=c,history=hist,policy=policy)
        i=q["record"]["next_index"]
        if i is None:break
        hist.append({"index":i,"label":y[i]})
    rec=q["record"];pred=rec["predictions"];seen={x["index"] for x in hist}
    return {"correct":sum(v is not None and v==y[i] for i,v in enumerate(pred)),
            "wrong":sum(v is not None and v!=y[i] for i,v in enumerate(pred)),
            "abstained":sum(v is None for v in pred),"probes":len(hist),
            "complete":int(tuple(pred)==y),
            "unseen_correct":sum(i not in seen and v is not None and v==y[i] for i,v in enumerate(pred)),
            "contradicted":rec["active"]!="unrestricted" and rec["surviving_counts"][rec["active"]]==0,
            "forecast":q}

def _elig(b,n):
    return ["abstain"]+[k for k,(_,c) in STRATEGIES.items() if c<=b and c<=n]

def _roster(e,h,cases):
    r=_checked(e,h);roles=tuple(r["roles"]);n=1<<len(roles)
    cases=tuple(cases)
    if not 2<=len(cases)<=24:raise ValueError("Two to 24 cases required")
    records=_records([x["task"] for x in cases],roles)
    prior=(*r["training"],*r["revision_evidence"])
    if {x["task_id"] for x in records}&{x["task_id"] for x in prior} or {tuple(x["model_digests"]) for x in records}&{tuple(x["model_digests"]) for x in prior}:
        raise ValueError("Prior evidence reused")
    pairs=[tuple(x["model_digests"]) for x in records]
    if len(set(pairs))!=len(pairs):raise ValueError("Repeated model pair")
    byid={x["task_id"]:x for x in records}
    rows=[]
    for c in cases:
        t=c["task"];meta=dict(c["context"]);_context(meta)
        b=_budget(c["budget"],n)
        rows.append({"task_id":t["task_id"],"context":meta,"budget":b,"evidence":byid[t["task_id"]]})
    return sorted(rows,key=lambda x:x["task_id"])

def learn(e,h,cases):
    """Learn from replayed historical performance, never handwritten rewards."""
    cases=tuple(cases);rows=_roster(e,h,cases);r=_checked(e,h);n=1<<len(r["roles"])
    byid={c["task"]["task_id"]:c["task"] for c in cases}
    for row in rows:
        outcomes={}
        for k in _elig(row["budget"],n):
            score=_roll(e,h,byid[row["task_id"]],k,row["budget"])
            outcomes[k]={"score":{a:b for a,b in score.items() if a!="forecast"},
                         "forecast_sha256":score["forecast"]["sha256"] if score["forecast"] else None,
                         "utility":str(_utility(score))}
        row["outcomes"]=outcomes
    rec={"schema":SCHEMA,"evolution_sha256":h,"roles":r["roles"],"history":rows,
         "features":list(FEATURES),"strategies":{k:list(v) for k,v in STRATEGIES.items()},
         "utility":"correct - 4*wrong - 2*probes","minimum_context_support":2,
         "generalization":"UNVERIFIED","action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def _memory(m,h):
    r=m["record"]
    if r["schema"]!=SCHEMA or digest(r)!=h or m["sha256"]!=h:raise ValueError("Memory digest mismatch")
    return r

def choose(m,h,task_id,context,*,budget,mode="contextual"):
    """Before any task outcome, choose a strategy and freeze its rationale."""
    r=_memory(m,h);key=_context(context);n=1<<len(r["roles"]);b=_budget(budget,n)
    if type(task_id) is not str or not task_id or task_id in {x["task_id"] for x in r["history"]}:
        raise ValueError("Fresh task ID required")
    if mode not in ("contextual","pooled",*STRATEGIES,"abstain"):raise ValueError("Unknown mode")
    available=_elig(b,n)
    # Compare on matched available histories, avoiding changing denominators.
    pool=[x for x in r["history"] if all(k in x["outcomes"] for k in available)]
    exact=[x for x in pool if _context(x["context"])==key]
    source=exact if mode=="contextual" else pool
    scores={}
    for k in available:
        values=[F(x["outcomes"][k]["utility"]) for x in source]
        if values:scores[k]=sum(values,F(0))/len(values)
    if mode in STRATEGIES or mode=="abstain":
        selected=mode if mode in available else "abstain";reason="FIXED_CONTROL"
    elif len(source)<r["minimum_context_support"]:
        selected="empirical" if "empirical" in available else "abstain"
        reason="UNKNOWN_OR_INSUFFICIENT_CONTEXT" if mode=="contextual" else "INSUFFICIENT_HISTORY"
    else:
        selected=min(scores,key=lambda k:(-scores[k],STRATEGIES.get(k,(None,0))[1],k))
        reason="LEARNED_CONTEXT_UTILITY" if mode=="contextual" else "POOLED_HISTORY_UTILITY"
    rec={"memory_sha256":h,"task_id":task_id,"context":dict(context),"budget":b,"mode":mode,
         "selected":selected,"reason":reason,"support":len(source),
         "evidence_ids":[x["task_id"] for x in source],
         "mean_utilities":{k:str(v) for k,v in sorted(scores.items())},
         "conditional_not_certified":True,"action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def freeze(m,h,roster):
    r=_memory(m,h);ids=tuple(roster)
    if not 2<=len(ids)<=24 or any(type(x) is not str or not x for x in ids) or len(set(ids))!=len(ids) or set(ids)&{x["task_id"] for x in r["history"]}:
        raise ValueError("Fresh validation roster required")
    rec={"memory_sha256":h,"roster":sorted(ids),"modes":["contextual","pooled",*STRATEGIES,"abstain"],
         "rule":"ZERO_WRONG_AND_STRICTLY_HIGHER_UTILITY_THAN_POOLED_AND_ALL_FIXED",
         "action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def validate(e,eh,m,mh,protocol,ph,cases):
    r=_memory(m,mh)
    if r["evolution_sha256"]!=eh:raise ValueError("Wrong evolution")
    pr=protocol["record"]
    if protocol["sha256"]!=ph or digest(pr)!=ph or pr!=freeze(m,mh,pr["roster"])["record"]:
        raise ValueError("Protocol mismatch")
    cases=tuple(cases);roster=_roster(e,eh,cases)
    if [x["task_id"] for x in roster]!=pr["roster"]:raise ValueError("Roster mismatch")
    used={tuple(x["evidence"]["model_digests"]) for x in r["history"]}
    if any(tuple(x["evidence"]["model_digests"]) in used for x in roster):raise ValueError("History model reused")
    totals={k:dict(correct=0,wrong=0,abstained=0,probes=0,complete=0,unseen_correct=0,utility=0) for k in pr["modes"]}
    reports=[]
    for case in sorted(cases,key=lambda c:c["task"]["task_id"]):
        t=case["task"];entry={"task_id":t["task_id"],"modes":{}}
        for mode in pr["modes"]:
            decision=choose(m,mh,t["task_id"],case["context"],budget=case["budget"],mode=mode)
            result=_roll(e,eh,t,decision["record"]["selected"],case["budget"])
            score={k:result[k] for k in totals[mode] if k!="utility"}
            score["utility"]=int(_utility(result))
            for k,v in score.items():totals[mode][k]+=v
            entry["modes"][mode]={"decision":decision,"score":score,"forecast":result["forecast"],
                                  "revision_signal":"REVIEW_METHOD_OR_CONTEXT" if result["wrong"] or result["contradicted"] else "NONE"}
        reports.append(entry)
    x=totals["contextual"]
    ok=x["wrong"]==0 and all(x["utility"]>v["utility"] for k,v in totals.items() if k!="contextual")
    return {"status":"CONTEXTUAL_ROUTING_SUPPORTED_ON_ROSTER" if ok else "CONTEXTUAL_ROUTING_REJECTED",
            "totals":totals,"tasks":reports,"protocol_sha256":ph,
            "independence":"NOT_AUTHENTICATED","runtime_registration":False,"action_authorized":False}
