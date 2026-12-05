"""v0.42: infer missing resource specifications and compose hypothetical mechanisms.

Reuses v0.41 structural partition and v0.30 solver. Primitive descriptions
are declared knowledge, not independently established engineering facts.
"""
from copy import deepcopy
from itertools import combinations
from predictive_revision import digest
from negotiation_v30 import negotiate,_validate
from structural_invention_v41 import invent as partition,_feasible,_full

SCHEMA="ARIO_208_CAPABILITY_INVENTION_V1"
def _wrap(r):return {"record":r,"sha256":digest(r)}
def _text(x):return type(x) is str and 0<len(x.strip())<=300
def _int(x,lo=0,hi=10000):return type(x) is int and lo<=x<=hi

def _inputs(p,nomination,knowledge,known):
    _validate(p)
    if not isinstance(nomination,dict) or set(nomination)!={"rule_index","source_ref","assumption"}:
        raise ValueError("Explicit replaceable rule nomination required")
    i=nomination["rule_index"]
    if not _int(i,0,len(p["global_rules"])-1) or not all(_text(nomination[k]) for k in ("source_ref","assumption")):
        raise ValueError("Invalid nomination")
    rule=p["global_rules"][i]
    if rule["op"]!="sum_lte" or rule["value"]<0 or p["cost_feature"] in rule["features"] or not 2<=len(rule["features"])<=4:
        raise ValueError("Unsupported capacity rule")
    if any(any(type(v) is not int or v<0 for v in p["dimensions"][f]) for f in rule["features"]):
        raise ValueError("Nonnegative integer demands required")
    if len(p["dimensions"])>=8 or "structural_activation" in p["dimensions"]:raise ValueError("No activation dimension")
    if not isinstance(known,list) or len(known)>3:raise ValueError("Known resource bound")
    if not isinstance(knowledge,list) or len(knowledge)>12:raise ValueError("Knowledge bound")
    ids=set()
    for k in knowledge:
        if not isinstance(k,dict) or set(k)!={"id","kind","domain","interface","capacity","cost","features","source_ref"}:
            raise ValueError("Invalid primitive")
        if not all(_text(k[x]) for x in ("id","domain","interface","source_ref")) or k["id"] in ids or k["kind"] not in ("supply","separation"):
            raise ValueError("Invalid primitive identity")
        ids.add(k["id"])
        if not _int(k["capacity"],1) or not _int(k["cost"]) or not isinstance(k["features"],list) or not k["features"] or any(type(x) is not str or x not in rule["features"] for x in k["features"]) or len(set(k["features"]))!=len(k["features"]):
            raise ValueError("Invalid primitive contract")
    return rule

def _gaps(rule,rows):
    fs=rule["features"];cap=rule["value"];out=[]
    for n in range(1,len(fs)):
        for moved in combinations(fs,n):
            rest=[f for f in fs if f not in moved]
            possible=[]
            for x in rows:
                c=x["config"]
                if sum(c[f] for f in rest)>cap:continue
                required=sum(c[f] for f in moved)
                if required<=0:continue
                possible.append((required,x["cost"],x["id"]))
            # Pareto requirement pairs; a lower required capacity and lower
            # existing cost both make a future capability easier to realize.
            pairs=sorted({(a,b) for a,b,_ in possible})
            frontier=[(a,b) for a,b in pairs if not any(c<=a and d<=b and (c,d)!=(a,b) for c,d in pairs)]
            for a,b in frontier:
                core={"moved_features":list(moved),"minimum_capacity":a,"existing_cost":b}
                out.append({**core,"id":digest(core),"witness_ids":sorted(i for x,y,i in possible if (x,y)==(a,b))})
    return out

def synthesize(problem,nomination,knowledge,*,known_resources=()):
    known=list(known_resources);rule=_inputs(problem,nomination,knowledge,known)
    base=negotiate(problem);base_rows=_feasible(base)
    known_result=partition(problem,{**nomination,"resources":known}) if known else None
    known_feasible=bool(known_result and known_result["record"]["selected"])
    relaxed=deepcopy(problem);del relaxed["global_rules"][nomination["rule_index"]]
    diagnostic=negotiate(relaxed)
    # Strong target: all original needs met, not merely minimum thresholds.
    full=[x for x in _feasible(diagnostic) if _full(x)]
    gaps=_gaps(rule,full) if not base_rows and not known_feasible else []
    for g in gaps:g["maximum_activation_cost"]=problem["budget"]-g["existing_cost"]
    candidates=[];rejected=[]
    for s in sorted(knowledge,key=lambda k:k["id"]):
        if s["kind"]!="supply" or not gaps:continue
        for t in sorted(knowledge,key=lambda k:k["id"]):
            if t["kind"]!="separation":continue
            ids=[s["id"],t["id"]]
            if s["domain"]==t["domain"] or s["interface"]!=t["interface"]:
                rejected.append({"primitives":ids,"reason":"NO_DECLARED_CROSS_DOMAIN_INTERFACE"});continue
            features=sorted(set(s["features"])&set(t["features"]))
            capacity=min(s["capacity"],t["capacity"])
            cost=s["cost"]+t["cost"]
            covers=[g["id"] for g in gaps if set(g["moved_features"])<=set(features) and capacity>=g["minimum_capacity"] and cost<=g["maximum_activation_cost"]]
            if not covers:
                rejected.append({"primitives":ids,"reason":"NO_GAP_SPECIFICATION_MET"});continue
            core={"primitives":ids,"domains":[s["domain"],t["domain"]],"interface":s["interface"],
                  "capacity":capacity,"cost":cost,"features":features}
            cid=digest(core)
            resource={"id":"invented-"+cid[:20],"capacity":capacity,"cost":cost,"eligible_features":features,
                      "source_ref":"hypothetical-composition:"+cid,
                      "independence":"Requires a verified independent supply/separation composition; not established."}
            result=partition(problem,{**nomination,"resources":[resource]})
            sel=result["record"]["selected"]
            # The selected design must satisfy the stricter all-needs target.
            if not sel or not sel["example"]["all_needs_met"]:
                rejected.append({"primitives":ids,"reason":"FULL_SOLVER_REPLAY_REJECTED"});continue
            moved=sel["allocation"][resource["id"]];cfg=sel["example"]["config"]
            headroom=capacity-sum(cfg[f] for f in moved)
            original_headroom=rule["value"]-sum(cfg[f] for f in sel["allocation"]["original"])
            candidates.append({**core,"id":cid,"resource":resource,"gap_ids":covers,
                               "source_refs":[s["source_ref"],t["source_ref"]],
                               "partition_sha256":result["sha256"],"structure":sel,
                               "new_opportunities":{"new_bank_unused_capacity":headroom,
                                  "original_bank_unused_capacity":original_headroom,
                                  "meaning":"HYPOTHETICAL_HEADROOM_NOT_A_NEW_VERIFIED_CAPABILITY"},
                               "qualification":[{"metric":"capacity","minimum":sum(cfg[f] for f in moved)},
                                  {"metric":"independence","required":True},
                                  {"metric":"compatible_features","required":moved},
                                  {"metric":"activation_cost","maximum":problem["budget"]-cfg["cost"]-sum(
                                      x["amount"] for x in problem.get("capability_costs",[]) if cfg[x["feature"]]==x["value"]) }],
                               "status":"HYPOTHETICAL_COMPOSITION"})
    candidates.sort(key=lambda x:(x["cost"],-x["new_opportunities"]["new_bank_unused_capacity"],x["id"]))
    status=("BASELINE_ALREADY_FEASIBLE" if base_rows else "KNOWN_RESOURCE_ALREADY_SUFFICIENT" if known_feasible else
            "NO_FULL_NEED_TARGET_AFTER_DIAGNOSTIC" if not full else "NO_SPECIFICATION_IN_SPLIT_GRAMMAR" if not gaps else
            "NO_MECHANISM_IN_DECLARED_KNOWLEDGE" if not candidates else "HYPOTHETICAL_CAPABILITY_PROPOSED")
    return _wrap({"schema":SCHEMA,"problem":deepcopy(problem),"nomination":deepcopy(nomination),
                  "knowledge":deepcopy(knowledge),"known_resources":deepcopy(known),
                  "baseline_sha256":base["sha256"],"known_sha256":known_result["sha256"] if known_result else None,
                  "diagnostic_sha256":diagnostic["sha256"],"diagnostic_only":True,
                  "gap_specifications":gaps,"candidates":candidates,"rejections":rejected,
                  "selected_id":candidates[0]["id"] if candidates else None,"status":status,
                  "unrepresented":problem["unrepresented"],"engineering_validity":"NOT_ESTABLISHED",
                  "action_authorized":False})

def qualify(model,h,candidate_id,observations):
    r=model["record"]
    if model["sha256"]!=h or digest(r)!=h or r["schema"]!=SCHEMA or synthesize(r["problem"],r["nomination"],r["knowledge"],known_resources=r["known_resources"])!=model:
        raise ValueError("Invention record does not reproduce")
    c=next((x for x in r["candidates"] if x["id"]==candidate_id),None)
    if c is None:raise ValueError("Unknown candidate")
    if not isinstance(observations,dict) or set(observations)!={"candidate_id","capacity","independent","features","cost","source_ref"} or observations["candidate_id"]!=candidate_id:
        raise ValueError("Observations must bind candidate")
    o=observations
    if not _text(o["source_ref"]) or not _int(o["capacity"]) or not _int(o["cost"]) or type(o["independent"]) is not bool or not isinstance(o["features"],list) or any(type(x) is not str or x not in c["features"] for x in o["features"]) or len(set(o["features"]))!=len(o["features"]):
        raise ValueError("Invalid qualification observations")
    result=None
    if o["independent"] and o["capacity"]>0 and o["features"]:
        resource={**c["resource"],"capacity":o["capacity"],"cost":o["cost"],"eligible_features":o["features"],"source_ref":o["source_ref"]}
        result=partition(r["problem"],{**r["nomination"],"resources":[resource]})
    # Test original allocation, not a replacement selected after seeing the result.
    same=next((x for x in result["record"]["structures"] if x["allocation"]==c["structure"]["allocation"]),None) if result else None
    ok=bool(same and same["full_need_count"])
    return _wrap({"schema":"ARIO_208_CAPABILITY_QUALIFICATION_V1","invention_sha256":h,"candidate_id":candidate_id,
                  "observations":deepcopy(o),"replay_sha256":result["sha256"] if result else None,
                  "original_allocation_under_observations":same,
                  "status":"CONDITIONALLY_SUPPORTED_BY_DECLARED_OBSERVATIONS" if ok else "ORIGINAL_ALLOCATION_FAILS_DECLARED_QUALIFICATION",
                  "evidence":"CALLER_DECLARED_NOT_AUTHENTICATED","engineering_validity":"NOT_ESTABLISHED","action_authorized":False})
