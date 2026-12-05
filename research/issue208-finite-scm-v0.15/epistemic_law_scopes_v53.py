"""v0.53: learn conditional scopes of v0.52 laws across declared worlds."""
import json
from itertools import permutations
from epistemic_interactions_v52 import (SCHEMA as PARENT, RULES, freeze as prior_freeze,
                                         coords, complete, measure, predict)
from epistemic_dimensions_v51 import rows_check, text
from method_audit_v34 import require
from unknown_geography_v48 import check
from unknown_variable_v29 import digest

SCHEMA="ARIO_208_EPISTEMIC_LAW_SCOPES_V1"
FEATURES=("coupling","ordering","feedback")

def inspect_world(w,axes,ids,refs,names):
    require(type(w) is dict and set(w)=={"id","structure","structure_ref","rows"},"bad world")
    name=w["id"]; ref=w["structure_ref"]; s=w["structure"]
    require(text(name) and name not in names and text(ref) and ref not in refs,"reused world or structure")
    require(type(s) is dict and set(s)==set(FEATURES) and
            all(v is None or type(v) is int and v in (0,1) for v in s.values()),"bad structure")
    refs.add(ref)
    new_ids,new_refs=rows_check(w["rows"],[name],ids,refs)
    ids.update(new_ids);refs.update(new_refs);names.add(name)
    scores={n:measure(w["rows"],lambda r,n=n:predict(r,axes,n)) for n in RULES}
    full=complete(w["rows"],axes) and all(coords(r,axes) is not None for r in w["rows"])
    winners=[n for n,x in scores.items() if full and x["correct"]==len(w["rows"])]
    status=("INCOMPLETE_OBSERVATIONS" if not full else "OUTSIDE_LAW_GRAMMAR" if not winners
            else "LAW_FITS_DECLARED_WORLD")
    return {"id":name,"structure":s,"structure_ref":ref,"scores":scores,
            "winners":winners,"status":status}

def choose(s,c):
    v=s[c["feature"]]
    return None if v is None else c["rules"][v]

def inspect(worlds,axes,ids,refs,names):
    require(type(worlds) is list and 2<=len(worlds)<=32,"bad world roster")
    return [inspect_world(w,axes,ids,refs,names) for w in worlds]

def freeze(axis_parent,axis_digest,parent,parent_digest,worlds):
    check(parent,parent_digest,PARENT);p=parent["record"]
    require(prior_freeze(axis_parent,axis_digest,p["axes"],p["training"])==parent,"parent replay mismatch")
    require(bool(p["survivors"]),"no prior law")
    ids,refs,names=set(p["used_ids"]),set(p["used_refs"]),set(axis_parent["record"]["domains"])
    reports=inspect(worlds,p["axes"],ids,refs,names)
    good=[r for r in reports if len(r["winners"])==1 and None not in r["structure"].values()]
    counts={n:sum(r["winners"]==[n] for r in good) for n in RULES}
    old=set(p["survivors"])
    prior_boundary=(any(old&set(r["winners"]) for r in good)
                    and any(not old&set(r["winners"]) for r in good))
    candidates=[]
    if len(good)==len(reports) and prior_boundary:
        for f in FEATURES:
            for a,b in permutations(RULES,2):
                c={"feature":f,"rules":[a,b]}
                if min(counts[a],counts[b])>=2 and all(choose(r["structure"],c)==r["winners"][0] for r in good):
                    candidates.append(c)
    rec={"schema":SCHEMA,"parent_sha256":parent_digest,"axis_sha256":axis_digest,"axes":p["axes"],
         "worlds":worlds,"reports":reports,"prior_law_boundary_observed":prior_boundary,
         "candidates":candidates,"used_ids":sorted(ids),"used_refs":sorted(refs),"used_worlds":sorted(names),
         "status":"META_LAW_CANDIDATES_FROZEN" if candidates else "SCOPE_UNRESOLVED",
         "action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate(axis_parent,axis_digest,parent,parent_digest,plan,plan_digest,worlds):
    check(plan,plan_digest,SCHEMA);p=plan["record"]
    require(freeze(axis_parent,axis_digest,parent,parent_digest,p["worlds"])==plan,"plan replay mismatch")
    reports=inspect(worlds,p["axes"],set(p["used_ids"]),set(p["used_refs"]),set(p["used_worlds"]))
    axes=p["axes"]; total=sum(len(w["rows"]) for w in worlds)
    def aggregate(selector):
        ss=[]
        for w in worlds:
            n=selector(w["structure"])
            ss.append(measure(w["rows"],lambda r: None if n is None else predict(r,axes,n)))
        return {k:sum(x[k] for x in ss) for k in ("correct","wrong","abstained")}
    constants={n:aggregate(lambda s,n=n:n) for n in RULES}
    # Exact structure lookup: no extrapolation to unobserved signatures.
    table={}
    for r in p["reports"]:
        key=tuple(r["structure"][f] for f in FEATURES)
        table.setdefault(key,set()).update(r["winners"])
    def lookup(s):
        key=tuple(s[f] for f in FEATURES); v=table.get(key,set())
        return next(iter(v)) if None not in key and len(v)==1 else None
    pooled=aggregate(lookup)
    best=max(v["correct"] for v in constants.values())
    results=[]
    for c in p["candidates"]:
        selections=[choose(w["structure"],c) for w in worlds]
        scores=aggregate(lambda s:choose(s,c))
        full=(set(selections)==set(c["rules"]) and all(
            r["winners"]==[n] for r,n in zip(reports,selections)))
        results.append({"candidate":c,"scores":scores,"selections":selections,
                        "both_scopes_replicated":full,
                        "supported":full and scores["correct"]==total and scores["correct"]>best,
                        "beats_exact_structure_lookup":scores["correct"]>pooled["correct"]})
    return {"plan_sha256":plan_digest,"holdout_sha256":digest(worlds),"world_reports":reports,
            "constant_laws":constants,"exact_structure_lookup":pooled,"results":results,
            "status":"CONDITIONAL_SCOPE_TRANSFER_SUPPORTED" if any(r["supported"] for r in results)
                     else "SCOPE_TRANSFER_NOT_SUPPORTED",
            "scope":"DECLARED_BINARY_WORLD_FEATURES_ONLY","causal_status":"NOT_ESTABLISHED",
            "independence":"NOT_ESTABLISHED","adoption_authorized":False,"action_authorized":False}
