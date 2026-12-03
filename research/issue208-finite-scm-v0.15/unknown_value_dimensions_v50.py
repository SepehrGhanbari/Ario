"""Bounded discovery of omitted value dimensions, not moral truth."""
from copy import deepcopy
from predictive_revision import digest
from opportunity_value_v47 import assess
from unknown_variable_v29 import specs,value
from shared_principles_v37 import _current

SCHEMA="ARIO_208_UNKNOWN_VALUE_DIMENSIONS_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=300

def parent(m,h,a,ah):
    r=a["record"]
    if a["sha256"]!=ah or digest(r)!=ah or assess(m,h,r["parties"],r["scenarios"],unrepresented=r["unrepresented"])!=a:
        raise ValueError("Assessment mismatch")
    return r

def context(row):
    return digest({"cost":row["cost"],"status":row["status"],
        "scenarios":[{"id":s["scenario"],"permission":s["permission"],"original_service":s["original_service"],
            "effects":{p:{k:None if v is None else [v["low"],v["high"]] for k,v in e.items()} for p,e in s["effects"].items()}} for s in row["scenario_effects"]]})

def proposition(ah,e):
    return {"assessment_sha256":ah,**{k:v for k,v in e.items() if k!="history"},
            "comparison":"ENDORSE_EXPERIENCED_USE_OVER_DECLARED_REFERENCE"}

def rows(a,ah,es):
    if not isinstance(es,list) or not 4<=len(es)<=128:raise ValueError("Episode bound")
    options={x["id"]:x for x in a["rows"]};ids=set();refs=set();out=[]
    for e in es:
        if not isinstance(e,dict) or set(e)!={"id","option_id","party","context","events","trace_ref","coverage","history"}:
            raise ValueError("Invalid experience")
        if not all(text(e[k]) for k in ("id","option_id","party","context","trace_ref")) or e["id"] in ids or e["trace_ref"] in refs:
            raise ValueError("Duplicate or malformed experience")
        if e["party"] not in a["parties"] or e["option_id"] not in options or e["coverage"] not in ("COMPLETE","UNKNOWN"):
            raise ValueError("Scope mismatch")
        ev=e["events"]
        if not isinstance(ev,list) or len(ev)>32 or any(not isinstance(x,dict) or set(x)!={"kind"} or not text(x["kind"]) or ":" in x["kind"] for x in ev):
            raise ValueError("Invalid trace")
        hist={} if e["history"] is None else {e["party"]:e["history"]}
        s=_current(hist,[e["party"]],"value-experience:"+e["id"],digest(proposition(ah,e)))[e["party"]]
        ref=s.get("source_ref")
        if ref is not None and (ref in refs or ref==e["trace_ref"]):raise ValueError("Repeated declaration")
        ids.add(e["id"]);refs.add(e["trace_ref"])
        if ref is not None:refs.add(ref)
        row=options[e["option_id"]];label=None
        if e["coverage"]=="COMPLETE" and row["status"]=="CONDITIONALLY_ADMISSIBLE":
            if s["state"]=="DECLARED_ENDORSEMENT":label=1
            elif s["state"]=="DISSENT":label=0
        out.append({"id":e["id"],"option_id":e["option_id"],"party":e["party"],
                    "stratum":digest([e["party"],e["context"],context(row)]),"events":ev,"label":label})
    return out,ids,refs

def groups(rs):
    g={}
    for x in rs:g.setdefault(x["stratum"],[]).append(x)
    return g

def check(spec,xs,minimum,direction):
    pairs=[(bool(value(spec,x["events"])),x) for x in xs if x["label"] is not None]
    counts=[sum(v==b for v,_ in pairs) for b in (False,True)]
    wrong=[x["id"] for v,x in pairs if x["label"]!=int(v==direction)]
    unknown=[x["id"] for x in xs if x["label"] is None]
    covered=min(counts)>=minimum and len({x["option_id"] for _,x in pairs})>=2
    return {"counts":counts,"counterexamples":wrong,"unresolved":unknown,
            "status":"COUNTEREXAMPLE" if wrong else "SUPPORTED" if covered and not unknown else "UNRESOLVED"}

def prepare(m,h,a,ah,episodes,*,minimum=2):
    if type(minimum) is not int or not 2<=minimum<=8:raise ValueError("Support bound")
    p=parent(m,h,a,ah);rs,ids,refs=rows(p,ah,episodes);g=groups(rs)
    residual=sorted(k for k,xs in g.items() if {x["label"] for x in xs if x["label"] is not None}=={0,1}
                    and len({x["option_id"] for x in xs if x["label"] is not None})>=2)
    kinds=sorted({e["kind"] for x in rs for e in x["events"]})
    if len(kinds)>12:raise ValueError("Vocabulary bound")
    candidates=[]
    for s in specs(kinds,["kind"]):
        fits=[];unresolved=[]
        for k in residual:
            supported=[b for b in (False,True) if check(s,g[k],minimum,b)["status"]=="SUPPORTED"]
            if len(supported)==1:fits.append({"stratum":k,"party":g[k][0]["party"],"positive_when":supported[0]})
            else:unresolved.append(k)
        if fits:
            core={"predicate":s,"predictions":fits,"unresolved_training_strata":unresolved}
            candidates.append({**core,"id":digest(core),
                "question":"Could "+s["id"]+" distinguish an omitted aspect of value, or is it a proxy?",
                "status":"DESCRIPTIVE_CANDIDATE_NOT_A_VALUE"})
    return wrap({"schema":SCHEMA,"assessment_sha256":ah,"opportunity_sha256":h,
        "episodes":deepcopy(episodes),"minimum":minimum,"used_ids":sorted(ids),"used_refs":sorted(refs),
        "residual_strata":residual,"candidates":candidates,"unrepresented":p["unrepresented"],
        "status":"CANDIDATES_FROZEN" if candidates else "NO_CANDIDATE_IN_DECLARED_GRAMMAR",
        "action_authorized":False})

def replicate(m,h,a,ah,plan,ph,episodes):
    p=plan["record"]
    if plan["sha256"]!=ph or digest(p)!=ph or prepare(m,h,a,ah,p["episodes"],minimum=p["minimum"])!=plan:
        raise ValueError("Plan does not reproduce")
    rs,ids,refs=rows(a["record"],ah,episodes)
    if ids&set(p["used_ids"]) or refs&set(p["used_refs"]):raise ValueError("Reused holdout evidence")
    g=groups(rs);results=[]
    for c in p["candidates"]:
        checks=[{**q,**check(c["predicate"],g.get(q["stratum"],[]),p["minimum"],q["positive_when"])} for q in c["predictions"]]
        status=("COUNTEREXAMPLE" if any(x["status"]=="COUNTEREXAMPLE" for x in checks) else
                "REPLICATED_IN_TESTED_SCOPE" if all(x["status"]=="SUPPORTED" for x in checks) and not c["unresolved_training_strata"] else "UNRESOLVED")
        results.append({"candidate_id":c["id"],"checks":checks,"status":status})
    return wrap({"schema":"ARIO_208_UNKNOWN_VALUE_HOLDOUT_V1","plan_sha256":ph,"episodes":deepcopy(episodes),
        "results":results,"unrepresented":p["unrepresented"],"causality":"NOT_ESTABLISHED",
        "normative_status":"NOT_ESTABLISHED","action_authorized":False})

def review(m,h,a,ah,plan,ph,z,zh,cid,histories):
    r=z["record"]
    if z["sha256"]!=zh or digest(r)!=zh or replicate(m,h,a,ah,plan,ph,r["episodes"])!=z:
        raise ValueError("Holdout does not reproduce")
    c=next((x for x in r["results"] if x["candidate_id"]==cid),None)
    if c is None or c["status"]!="REPLICATED_IN_TESTED_SCOPE":raise ValueError("No replicated candidate")
    parties=a["record"]["parties"]
    prop={"plan_sha256":ph,"holdout_sha256":zh,"candidate_id":cid,"meaning":"REVIEW_PROPOSED_VALUE_DIMENSION"}
    current=_current(histories,parties,"value-dimension:"+cid,digest(prop))
    covered={x["party"] for x in c["checks"] if x["status"]=="SUPPORTED"}
    states={x["state"] for x in current.values()}
    status=("DISSENT_RETAINED" if "DISSENT" in states else
            "DECLARED_SHARED_RESEARCH_CANDIDATE" if states=={"DECLARED_ENDORSEMENT"} and covered==set(parties) and not r["unrepresented"] else "PROVISIONAL_OR_UNRESOLVED")
    return wrap({"schema":"ARIO_208_UNKNOWN_VALUE_REVIEW_V1","proposition":prop,"participants":current,
        "replicated_parties":sorted(covered),"status":status,"existing_axes_modified":False,
        "consent":"NOT_AUTHENTICATED","action_authorized":False})
