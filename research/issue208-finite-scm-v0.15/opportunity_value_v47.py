"""v0.47: conditional plural value assessment of discovered opportunities.

Reuses v0.43 closure, v0.26 scenario/Pareto idea and v0.39 nonaggregation.
Values are declared scenario intervals, not measured welfare or moral truth.
"""
from copy import deepcopy
from predictive_revision import digest
from opportunity_closure_v43 import discover

SCHEMA="ARIO_208_OPPORTUNITY_VALUE_V1"
AXES=("freedom","knowledge","quality_of_life","growth","efficiency","economic_gain")
BASE="KEEP_ORIGINAL_SERVICE_NO_NEW_USE"

def _wrap(r):return {"record":r,"sha256":digest(r)}
def _text(x):return type(x) is str and 0<len(x.strip())<=300
def _int(x,lo=-100,hi=100):return type(x) is int and lo<=x<=hi

def _parent(model,h):
    r=model["record"]
    if model["sha256"]!=h or digest(r)!=h or discover(r["sources"],r["inventory"],r["recipes"],budget=r["budget"],independence_ref=r["independence_ref"])!=model:
        raise ValueError("Opportunity closure does not reproduce")
    return r

def _validate(scenarios,parties,ids,budget):
    if not isinstance(parties,list) or not 1<=len(parties)<=8 or any(not _text(x) for x in parties) or len(set(parties))!=len(parties):
        raise ValueError("Invalid represented roster")
    if not isinstance(scenarios,list) or not 1<=len(scenarios)<=8:raise ValueError("Scenario bound")
    seen=set()
    for s in scenarios:
        if not isinstance(s,dict) or set(s)!={"id","source_ref","budget","floors","options"} or not _text(s["id"]) or s["id"] in seen or not _text(s["source_ref"]) or not _int(s["budget"],0,budget):
            raise ValueError("Invalid scenario")
        seen.add(s["id"])
        if not isinstance(s["floors"],dict) or set(s["floors"])!=set(parties):raise ValueError("Missing stakeholder floors")
        for f in s["floors"].values():
            if not isinstance(f,dict) or not set(f)<=set(AXES) or any(not _int(v,-100,0) for v in f.values()):
                raise ValueError("Invalid noncompensatory floor")
        if not isinstance(s["options"],dict) or set(s["options"])!=ids:raise ValueError("Explicit coverage of each opportunity required")
        for o in s["options"].values():
            if not isinstance(o,dict) or set(o)!={"permission","original_service","effects"} or o["permission"] not in ("allowed","denied","unknown") or o["original_service"] not in ("preserved","lost","unknown"):
                raise ValueError("Invalid declared option constraints")
            if not isinstance(o["effects"],dict) or set(o["effects"])!=set(parties):raise ValueError("Missing stakeholder")
            for p in o["effects"].values():
                if not isinstance(p,dict) or set(p)!=set(AXES):raise ValueError("Explicit axis coverage required")
                for v in p.values():
                    if v is None:continue
                    if not isinstance(v,dict) or set(v)!={"low","high","source_ref"} or not _int(v["low"]) or not _int(v["high"]) or v["low"]>v["high"] or not _text(v["source_ref"]):
                        raise ValueError("Invalid impact interval")
    return sorted(deepcopy(scenarios),key=lambda x:x["id"])

def _dominates(a,b,*,include_cost):
    if include_cost and a["cost"]>b["cost"]:return False
    strict=include_cost and a["cost"]<b["cost"]
    for ar,br in zip(a["scenario_effects"],b["scenario_effects"]):
        for party in ar["effects"]:
            for axis in AXES:
                av=ar["effects"][party][axis];bv=br["effects"][party][axis]
                if av is None or bv is None or av["low"]<bv["high"]:return False
                strict=strict or av["low"]>bv["high"]
    return strict

def assess(model,h,parties,scenarios,*,unrepresented):
    parent=_parent(model,h)
    ops=parent["opportunities"];ids={x["id"] for x in ops}
    if len(ids)!=len(ops) or BASE in ids:raise ValueError("Invalid opportunity IDs")
    ss=_validate(scenarios,parties,ids,parent["budget"]);parties=sorted(parties)
    if not isinstance(unrepresented,list) or any(not _text(x) or x in parties for x in unrepresented) or len(set(unrepresented))!=len(unrepresented):
        raise ValueError("Invalid coverage")
    missing=sorted(set(unrepresented)|set(x for s in parent["sources"] for x in s["model"]["record"]["unrepresented"]))
    if set(missing)&set(parties):raise ValueError("Parent missing representation cannot silently be resolved here")
    rows=[]
    for op in [{"id":BASE,"output":BASE,"cost":0,"new_domains":[],"trace":[]}]+ops:
        base=op["id"]==BASE;effects=[];violations=[];uncertain=[]
        for s in ss:
            if base:
                o={"permission":"allowed","original_service":"preserved","effects":{p:{a:{"low":0,"high":0,"source_ref":"REFERENCE_DELTA_ZERO"} for a in AXES} for p in parties}}
            else:o=s["options"][op["id"]]
            sid=s["id"]
            if op["cost"]>s["budget"]:violations.append([sid,"BUDGET"])
            for field,bad in (("permission","denied"),("original_service","lost")):
                if o[field]==bad:violations.append([sid,field.upper()])
                elif o[field]=="unknown":uncertain.append([sid,field.upper()])
            for p in parties:
                for a in AXES:
                    v=o["effects"][p][a];floor=s["floors"][p].get(a)
                    if v is None:uncertain.append([sid,p,a,"MISSING_IMPACT"]);continue
                    if floor is not None:
                        if v["high"]<floor:violations.append([sid,p,a,"FLOOR_VIOLATION"])
                        elif v["low"]<floor:uncertain.append([sid,p,a,"POSSIBLE_FLOOR_VIOLATION"])
            effects.append({"scenario":sid,"permission":o["permission"],"original_service":o["original_service"],"effects":deepcopy(o["effects"])})
        status="DECLARED_CONSTRAINT_VIOLATION" if violations else "UNRESOLVED_IMPACT_OR_CONSTRAINT" if uncertain else "CONDITIONALLY_ADMISSIBLE"
        rows.append({"id":op["id"],"output":op["output"],"cost":op["cost"],"new_domains":op["new_domains"],"trace":op["trace"],
                     "scenario_effects":effects,"violations":violations,"uncertainties":uncertain,"status":status})
    eligible=[x for x in rows if x["status"]=="CONDITIONALLY_ADMISSIBLE"]
    def frontier(cost):
        return sorted(x["id"] for x in eligible if not any(_dominates(y,x,include_cost=cost) for y in eligible))
    vf=frontier(False);cf=frontier(True)
    # Opportunity cost of a single allocation: report competing alternatives
    # and robustly foregone improvements, not a sum across incompatible uses.
    for x in rows:
        foregone=[]
        for y in eligible:
            if y["id"]==x["id"]:continue
            improvements=[]
            for a,b in zip(x["scenario_effects"],y["scenario_effects"]):
                for p in parties:
                    for axis in AXES:
                        v=a["effects"][p][axis];w=b["effects"][p][axis]
                        if v is not None and w is not None and w["low"]>v["high"]:
                            improvements.append({"scenario":a["scenario"],"party":p,"axis":axis,"minimum_difference":w["low"]-v["high"]})
            if improvements:foregone.append({"alternative_id":y["id"],"alternative_cost":y["cost"],"improvements":improvements})
        x["alternative_tradeoffs"]=foregone
    unknown=[x["id"] for x in rows if x["status"]=="UNRESOLVED_IMPACT_OR_CONSTRAINT"]
    candidate=vf[0] if len(vf)==1 and not unknown and not missing else None
    status=("INCOMPLETE_REPRESENTATION" if missing else "UNRESOLVED_OPTIONS_REMAIN" if unknown else
            "NO_NEW_USE_VALUE_LEADER" if candidate==BASE else "CONDITIONAL_VALUE_LEADER" if candidate else "PLURAL_VALUE_TRADEOFF")
    return _wrap({"schema":SCHEMA,"opportunity_sha256":h,"parties":parties,"unrepresented":missing,
                  "axes":list(AXES),"scenarios":ss,"rows":rows,"value_frontier":vf,"cost_aware_frontier":cf,
                  "conditional_value_leader":candidate,"status":status,
                  "comparison":"ONE_NEW_USE_OR_KEEP_ORIGINAL_SERVICE; NO SIMULTANEOUS ALLOCATION CLAIM",
                  "aggregation":"NONE; ROBUST INTERVAL DOMINANCE IN EVERY DECLARED SCENARIO",
                  "evidence":"DECLARED_EFFECTS_NOT_MEASURED","consent":"NOT_AUTHENTICATED","action_authorized":False})

def revise(model,h,previous,ph,scenarios,*,evidence_ref):
    old=previous["record"]
    if not _text(evidence_ref) or previous["sha256"]!=ph or digest(old)!=ph or old["schema"]!=SCHEMA or assess(model,h,old["parties"],old["scenarios"],unrepresented=old["unrepresented"])!=previous:
        raise ValueError("Prior assessment or evidence reference invalid")
    new=assess(model,h,old["parties"],scenarios,unrepresented=old["unrepresented"])
    nr=new["record"];prior=old["conditional_value_leader"]
    return _wrap({"schema":"ARIO_208_OPPORTUNITY_VALUE_REVISION_V1","prior_sha256":ph,"evidence_ref":evidence_ref,
                  "prior_leader":prior,"new_leader":nr["conditional_value_leader"],
                  "prior_under_new_evidence":next((x for x in nr["rows"] if x["id"]==prior),None),
                  "status":"LEADER_RETAINED" if prior==nr["conditional_value_leader"] and prior is not None else
                           "LEADER_REVISED" if prior!=nr["conditional_value_leader"] else "NO_UNIQUE_LEADER",
                  "updated":new,"action_authorized":False})
