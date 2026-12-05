"""v0.53-values: revise a temporal state representation after collisions.

Finite lag predicates, frozen rivals, exact synthetic pair-state contracts.
A discovered switching coordinate is not a discovered moral value.
"""
from copy import deepcopy
from itertools import combinations,product
from predictive_revision import digest
from value_ecosystem_v52 import checked as parent, bits, STATES, attractor
from shared_principles_v37 import _current

SCHEMA="ARIO_208_VALUE_ECOSYSTEM_REVISION_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=200
def grammar(roles):
    return ([{"op":"LAG_BIT","roles":[x]} for x in roles]+
            [{"op":"LAG_XOR","roles":list(x)} for x in combinations(roles,2)]+
            [{"op":"CHANGE","roles":[x]} for x in roles])
def feature(f,roles,a,b):
    i=roles.index(f["roles"][0])
    if f["op"]=="LAG_BIT":return a[i]
    if f["op"]=="CHANGE":return a[i]^b[i]
    return a[i]^a[roles.index(f["roles"][1])]
def annotate(parent_rows,annotations):
    if not isinstance(annotations,list) or len(annotations)!=len(parent_rows):raise ValueError("Incomplete historical alignment")
    byid={x["id"]:x for x in parent_rows};seen=set();refs={x["source_ref"] for x in parent_rows};out=[]
    for a in annotations:
        if not isinstance(a,dict) or set(a)!={"episode_id","previous","history_ref","alignment"} or a["episode_id"] not in byid or a["episode_id"] in seen or not text(a["history_ref"]) or a["history_ref"] in refs or a["alignment"]!="DECLARED_CONSECUTIVE_PAIR":
            raise ValueError("Invalid historical alignment")
        e=byid[a["episode_id"]];seen.add(a["episode_id"]);refs.add(a["history_ref"])
        out.append({"id":e["id"],"source_ref":e["source_ref"],"history_ref":a["history_ref"],
                    "previous":list(bits(a["previous"])),"state":e["state"],"next_state":e["next_state"],"mode":e["mode"]})
    return sorted(out,key=lambda x:x["id"])
def fit(rows,roles,f=None):
    cells={}
    for e in rows:
        a,b,y=map(bits,(e["previous"],e["state"],e["next_state"]))
        k=(b,feature(f,roles,a,b)) if f else (b,)
        cells.setdefault(k,set()).add(y)
    return {k:next(iter(v)) if len(v)==1 else None for k,v in cells.items()}
def encode(t):return [{"state":list(k[0]),"mode":k[1] if len(k)==2 else None,"next":list(v) if v is not None else None} for k,v in sorted(t.items())]
def freeze(models,p,ph,old,oh,regime,annotations):
    o=parent(models,p,ph,old,oh)
    if regime not in o["reports"] or o["reports"][regime]["status"]!="STATE_REPRESENTATION_COLLISION":
        raise ValueError("A parent representation collision is required")
    allrows=o["training"]+[x["episode"] for x in o["trace"]]
    rows=annotate([e for e in allrows if e["regime"]==regime],annotations)
    if len(rows)<16:raise ValueError("Insufficient history")
    roles=o["roles"];base=fit(rows,roles)
    candidates=[];rejected=[]
    for f in grammar(roles):
        t=fit(rows,roles,f)
        bad=sum(v is None for v in t.values())
        missing=16-len(t)
        if bad or missing:
            rejected.append({"feature":f,"conflicting_cells":bad,"missing_cells":missing});continue
        # Both switching modes must actually differ at some current state.
        if not any(t[(s,0)]!=t[(s,1)] for s in STATES):continue
        core={"feature":f,"table":encode(t)}
        candidates.append({**core,"id":digest(core),"status":"FROZEN_DESCRIPTIVE_RIVAL"})
    candidates.sort(key=lambda x:x["id"])
    questions=[]
    for a,b in product(STATES,repeat=2):
        preds={c["id"]:list(fit(rows,roles,c["feature"])[(b,feature(c["feature"],roles,a,b))]) for c in candidates}
        if len({tuple(x) for x in preds.values()})>1:
            questions.append({"previous":list(a),"state":list(b),"predictions":preds,
                              "purpose":"DISCRIMINATE_TEMPORAL_RIVALS","action_authorized":False})
    refs={e["source_ref"] for e in allrows}|{e["history_ref"] for e in rows}
    if len(refs)!=len(allrows)+len(rows):raise ValueError("History references overlap parent evidence")
    return wrap({"schema":SCHEMA,"parent_sha256":oh,"regime":regime,"roles":roles,
                 "annotations":deepcopy(annotations),"training":rows,
                 "parent_collisions":o["reports"][regime]["collisions"],"baseline":encode(base),
                 "candidates":candidates,"rejected":rejected,"questions":questions,
                 "used_ids":sorted(e["id"] for e in allrows),"used_refs":sorted(refs),
                 "status":"RIVALS_FROZEN" if candidates else "NO_REVISION_IN_GRAMMAR",
                 "scope":"DECLARED_BINARY_LAG_PREDICATES_NOT_LATENT_CAUSAL_IDENTIFICATION",
                 "action_authorized":False})
def read_holdout(es,plan):
    if not isinstance(es,list) or not 16<=len(es)<=128:raise ValueError("Holdout bound")
    ids=set(plan["used_ids"]);refs=set(plan["used_refs"])
    out=[]
    for e in es:
        if not isinstance(e,dict) or set(e)!={"id","source_ref","history_ref","previous","state","next_state","mode","regime","alignment"}:
            raise ValueError("Invalid holdout")
        if e["regime"]!=plan["regime"] or e["alignment"]!="DECLARED_CONSECUTIVE_PAIR" or e["mode"] not in ("natural","synthetic_pair_clamp"):
            raise ValueError("Holdout scope mismatch")
        if not all(text(e[k]) for k in ("id","source_ref","history_ref")) or e["id"] in ids or e["source_ref"] in refs or e["history_ref"] in refs or e["source_ref"]==e["history_ref"]:
            raise ValueError("Reused evidence")
        ids.add(e["id"]);refs.update((e["source_ref"],e["history_ref"]))
        for k in ("previous","state","next_state"):bits(e[k])
        out.append(deepcopy(e))
    return out
def score(es,fn):
    rows=[];correct=wrong=abstained=0
    for e in es:
        y=bits(e["next_state"]);v=fn(bits(e["previous"]),bits(e["state"]))
        status="ABSTAINED" if v is None else "CORRECT" if v==y else "COUNTEREXAMPLE"
        correct+=status=="CORRECT";wrong+=status=="COUNTEREXAMPLE";abstained+=status=="ABSTAINED"
        rows.append({"id":e["id"],"predicted":list(v) if v is not None else None,"observed":list(y),"status":status})
    return {"correct":correct,"wrong":wrong,"abstained":abstained,"rows":rows}
def dynamics(f,t,roles):
    # Lift lagged law to a closed 64-state graph; the mode is endogenous to
    # the preceding/current pair, not a supplied external schedule.
    table={a+b:b+t[(b,feature(f,roles,a,b))] for a,b in product(STATES,repeat=2)}
    groups={};switches=0
    for s,y in table.items():
        switches+=feature(f,roles,s[:3],s[3:])!=feature(f,roles,y[:3],y[3:])
        c,n=attractor(table,s);groups.setdefault(c,[]).append(s)
    return {"states":len(table),"mode_switch_edges":switches,
            "attractors":[{"period":len(c),"basin_size":len(b),"cycle":[list(x) for x in c],
                           "mode_cycle":[feature(f,roles,x[:3],x[3:]) for x in c]} for c,b in sorted(groups.items())],
            "status":"CONDITIONAL_DYNAMICS_NOT_OBSERVED"}
def evaluate(models,p,ph,old,oh,plan,h,holdout):
    r=plan["record"]
    if plan["sha256"]!=h or digest(r)!=h or freeze(models,p,ph,old,oh,r["regime"],r["annotations"])!=plan:
        raise ValueError("Plan does not replay")
    es=read_holdout(holdout,r);roles=r["roles"];base=fit(r["training"],roles)
    baseline=score(es,lambda a,b:base.get((b,)))
    results=[]
    for c in r["candidates"]:
        f=c["feature"];t=fit(r["training"],roles,f)
        s=score(es,lambda a,b:t.get((b,feature(f,roles,a,b))))
        coverage={(bits(e["state"]),feature(f,roles,bits(e["previous"]),bits(e["state"]))) for e in es}
        # Fresh combinations must include pairs not seen in training.
        seen={(bits(e["previous"]),bits(e["state"])) for e in r["training"]}
        novel={(bits(e["previous"]),bits(e["state"])) for e in es}-seen
        # Explicitly require fresh combinations in every reduced table cell.
        novel_cells={(b,feature(f,roles,a,b)) for a,b in novel}
        ok=s["wrong"]==s["abstained"]==0 and len(coverage)==len(novel_cells)==16 and s["correct"]>baseline["correct"]
        results.append({"id":c["id"],"feature":f,"score":s,"covered_cells":len(coverage),
                        "novel_pair_cells":len(novel_cells),"status":"COUNTEREXAMPLE" if s["wrong"] else "SUPPORTED_ON_DECLARED_HOLDOUT" if ok else "UNRESOLVED",
                        "dynamics":dynamics(f,t,roles) if ok else None})
    survivors=[x["id"] for x in results if x["status"]=="SUPPORTED_ON_DECLARED_HOLDOUT"]
    return wrap({"schema":"ARIO_208_VALUE_ECOSYSTEM_EVALUATION_V1","plan_sha256":h,"holdout":deepcopy(holdout),
                 "baseline":baseline,"results":results,"survivors":survivors,
                 "status":"REVISED_REPRESENTATION_SUPPORTED" if survivors else "NO_SUPPORTED_REVISION",
                 "old_evidence_retained":True,"operational_values_modified":False,"action_authorized":False})
def review(models,p,ph,old,oh,plan,h,result,rh,cid,parties,histories,*,unrepresented):
    r=result["record"]
    if result["sha256"]!=rh or digest(r)!=rh or evaluate(models,p,ph,old,oh,plan,h,r["holdout"])!=result or cid not in r["survivors"]:
        raise ValueError("Review requires reproduced supported candidate")
    if not isinstance(parties,list) or not 1<=len(parties)<=8 or not all(text(x) for x in parties) or len(set(parties))!=len(parties):
        raise ValueError("Invalid represented roster")
    if not isinstance(unrepresented,list) or not all(text(x) for x in unrepresented) or set(parties)&set(unrepresented) or len(set(unrepresented))!=len(unrepresented):
        raise ValueError("Invalid missing coverage")
    prop={"plan_sha256":h,"result_sha256":rh,"candidate_id":cid,"meaning":"REVIEW_TEMPORAL_RESEARCH_REPRESENTATION_ONLY"}
    current=_current(histories,parties,"ecosystem-revision:"+cid,digest(prop))
    states={x["state"] for x in current.values()}
    status="DISSENT_RETAINED" if "DISSENT" in states else "DECLARED_RESEARCH_ENDORSEMENT" if states=={"DECLARED_ENDORSEMENT"} and not unrepresented else "UNRESOLVED"
    return wrap({"schema":"ARIO_208_VALUE_ECOSYSTEM_REVIEW_V1","proposition":prop,"participants":current,"unrepresented":unrepresented,
                 "status":status,"operational_values_modified":False,"consent":"NOT_AUTHENTICATED","action_authorized":False})
