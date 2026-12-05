"""v0.56: conditional successor agency, not moral or operational authority."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
from future_responsibility_v55 import assess as replay_future, POLICIES
from cognition_world_v54 import V
from opportunity_closure_v43 import _stock,_search
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_SUCCESSOR_AGENCY_V1"
ROUTES=("retain","revise","reject","amend_procedure","challenge")
MARKER="__successor_route__"
def text(x):return type(x) is str and 0<len(x.strip())<=200

def validate(c,old):
    require(type(c) is dict and set(c)=={"source_ref","successors","unrepresented","regimes"},"bad contract")
    require(text(c["source_ref"]),"bad source")
    ps=c["successors"]; missing=c["unrepresented"]
    require(type(ps) is list and 1<=len(ps)<=8 and all(text(x) for x in ps) and len(set(ps))==len(ps),"bad successors")
    require(type(missing) is list and len(missing)<=8 and all(text(x) for x in missing)
            and len(set(missing))==len(missing) and not set(ps)&set(missing),"bad coverage")
    require(not set(ps)&set(old["unrepresented"]),"cannot silently resolve absent representation")
    require(type(c["regimes"]) is dict and set(c["regimes"])=={"0","1"},"need both regimes")
    refs={c["source_ref"]}
    for parties in c["regimes"].values():
        require(type(parties) is dict and set(parties)==set(ps),"incomplete successor roster")
        for routes in parties.values():
            require(type(routes) is dict and set(routes)==set(ROUTES),"incomplete route roster")
            for r in routes.values():
                require(type(r) is dict and set(r)=={"authority","veto","penalty","requirements","cost","source_ref"},"bad route")
                require(r["authority"] in ("successor","ancestor","unknown") and r["veto"] in ("none","ancestor","unknown")
                        and r["penalty"] in ("none","reported","unknown"),"bad procedure evidence")
                require(type(r["cost"]) is int and 0<=r["cost"]<=100 and text(r["source_ref"])
                        and r["source_ref"] not in refs,"bad route cost/reference")
                refs.add(r["source_ref"])
                stock=_stock(r["requirements"])
                require(bool(stock) and MARKER not in stock and not any(x.startswith("headroom:") for x in stock),"bad bundle")
    for s in old["stocks"].values():require(MARKER not in s,"reserved token")
    for r in old["recipes"]:
        require(MARKER not in r["requires"] and MARKER not in r["produces"] and r["id"]!=MARKER,"reserved recipe")
    return refs

def route(stock,recipes,budget,r):
    # One extra terminal recipe tests a jointly available prerequisite bundle.
    # Separate alternative outcomes need not be simultaneously exercised.
    probe={"id":MARKER,"requires":r["requirements"],"produces":{MARKER:1},"cost":r["cost"]}
    z=_search(stock,recipes+[probe],budget)
    witness=z["outputs"].get(MARKER)
    blockers=[];unknown=[]
    if r["authority"]=="ancestor":blockers.append("ANCESTOR_CONTROLS_DECISION")
    if r["veto"]=="ancestor":blockers.append("ANCESTOR_VETO")
    if r["penalty"]=="reported":blockers.append("REPORTED_PENALTY")
    for k in ("authority","veto","penalty"):
        if r[k]=="unknown":unknown.append(k)
    if not witness:blockers.append("NO_BUNDLE_PATH_IN_DECLARED_SEARCH")
    status="CONSTRAINED_IN_CONTRACT" if blockers else "UNRESOLVED" if unknown else "ROUTE_AVAILABLE_IN_CONTRACT"
    return {"status":status,"blockers":blockers,"unknown":unknown,"resource_witness":witness}

def assess(axis,ad,parent,pd,scope,sd,holdout,models,world_plan,wp,observations,
           previous,previous_pin,contract):
    old=previous["record"]
    require(previous_pin==previous["sha256"]==digest(old) and
            replay_future(axis,ad,parent,pd,scope,sd,holdout,models,world_plan,wp,observations,old["contract"])==previous,
            "future assessment replay mismatch")
    c=deepcopy(contract); oc=old["contract"]; refs=validate(c,oc)
    previous_refs=set(world_plan["record"]["used_refs"])|{r["source_ref"] for r in observations}
    previous_refs|={oc["source_ref"]}|{r["source_ref"] for r in oc["recipes"]}
    require(not refs&previous_refs,"reused procedural evidence")
    recipes=sorted(oc["recipes"],key=lambda r:r["id"])
    reports={}
    for policy in POLICIES:
        reports[policy]={}
        for regime,parties in c["regimes"].items():
            reports[policy][regime]={p:{n:route(oc["stocks"][regime],recipes,
                oc["budget"]-oc["costs"][policy],r) for n,r in rr.items()} for p,rr in parties.items()}
    bymodel={}
    for m in models:
        if m.model_id not in old["world_result"]["retained"]:continue
        out={}
        for a,iv in POLICIES.items():
            totals={p:{n:{s:F(0) for s in ("available","constrained","unresolved")} for n in ROUTES} for p in c["successors"]}
            complete={p:F(0) for p in c["successors"]}
            for state,w in m.exogenous_distribution.items():
                if not w:continue
                point=replace(m,exogenous_distribution={s:F(s==state) for s in m.exogenous_distribution})
                row=dict(zip(V,next(iter(point.distribution(V,iv)))))
                for p in c["successors"]:
                    rr=reports[a][str(row["C1"])][p]
                    codes={"ROUTE_AVAILABLE_IN_CONTRACT":"available","CONSTRAINED_IN_CONTRACT":"constrained","UNRESOLVED":"unresolved"}
                    for n,r in rr.items():totals[p][n][codes[r["status"]]]+=w
                    if all(r["status"]=="ROUTE_AVAILABLE_IN_CONTRACT" for r in rr.values()):complete[p]+=w
            out[a]={"routes":{p:{n:{k:str(v) for k,v in r.items()} for n,r in rr.items()} for p,rr in totals.items()},
                    "all_alternatives_individually_available":{p:str(v) for p,v in complete.items()},
                    "current_discovery":old["reports"][m.model_id]["policies"][a]["detected"]}
        bymodel[m.model_id]=out
    missing=sorted(set(c["unrepresented"])|set(oc["unrepresented"]))
    assessments={}
    for a in POLICIES:
        losses=[]
        for p in c["successors"]:
            for n in ROUTES:
                vals=[F(m[a]["routes"][p][n]["constrained"]) for m in bymodel.values()]
                if vals and max(vals)>0:losses.append({"party":p,"route":n,"min":str(min(vals)),"max":str(max(vals))})
        unknown=any(F(r["unresolved"])>0 for m in bymodel.values() for rr in m[a]["routes"].values() for r in rr.values())
        parent_status=old["assessments"][a]["status"]
        status=("PARENT_PERMISSION_DENIED" if parent_status=="DECLARED_PERMISSION_DENIED" else
                "UNRESOLVED_COVERAGE" if missing or unknown or not bymodel or parent_status=="UNRESOLVED_COVERAGE" else
                "SUCCESSOR_CONSTRAINT_REVIEW" if losses else "DECLARED_ROUTES_AVAILABLE_NOT_CONSENT")
        assessments[a]={"status":status,"constraint_ranges":losses,"parent_status":parent_status}
    rec={"schema":SCHEMA,"previous_sha256":previous_pin,"contract":c,"regime_reports":reports,
         "model_reports":bymodel,"assessments":assessments,"unrepresented":missing,
         "scope":"DECLARED_FINITE_PROCEDURES_ONLY","future_values":"NOT_INFERRED",
         "consent":"NOT_AUTHENTICATED","aggregation":"NONE","action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}
