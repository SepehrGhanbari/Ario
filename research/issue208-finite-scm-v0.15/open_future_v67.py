"""v0.67: conditional formation routes, without a mandate to create."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
from unknown_other_v66 import assess as prior, bounds
from future_responsibility_v55 import POLICIES
from successor_agency_v56 import route,MARKER
from opportunity_closure_v43 import _stock
from cognition_world_v54 import V
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_OPEN_FUTURE_V1"
ROUTES=("form","diverge","revise","decline")
def text(x):return type(x) is str and 0<len(x.strip())<=200
def assess(args,future,fp,other,op,contract):
    r=other["record"];p=future["record"];old=p["contract"]
    require(op==other["sha256"]==digest(r) and prior(args,future,fp,r["contract"])==other,"prior replay mismatch")
    c=deepcopy(contract)
    require(type(c) is dict and set(c)=={"source_ref","possibilities","regimes","unmodeled"},"bad contract")
    refs={old["source_ref"],r["contract"]["source_ref"]}|{x["source_ref"] for x in old["recipes"]}|{x["source_ref"] for x in r["contract"]["subjects"]}
    refs|=set(args[8]["record"]["used_refs"])|{x["source_ref"] for x in args[10]}
    def ref(x):
        require(text(x) and x not in refs,"reused source");refs.add(x)
    ref(c["source_ref"]);ps=c["possibilities"]
    require(type(ps) is list and 2<=len(ps)<=8 and all(text(x) for x in ps) and len(set(ps))==len(ps)
        and not set(ps)&(set(old["parties"])|set(old["unrepresented"])),"bad hypothetical possibility roster")
    require(type(c["unmodeled"]) is list and len(c["unmodeled"])<=16 and all(text(x) for x in c["unmodeled"])
        and len(set(c["unmodeled"]))==len(c["unmodeled"]) and not set(ps)&set(c["unmodeled"]),"bad coverage")
    require(type(c["regimes"]) is dict and set(c["regimes"])=={"0","1"},"need both regimes")
    for s in old["stocks"].values():require(MARKER not in s,"reserved marker")
    for z in old["recipes"]:require(MARKER not in z["requires"] and MARKER not in z["produces"] and z["id"]!=MARKER,"reserved marker")
    for g,poss in c["regimes"].items():
        require(type(poss) is dict and set(poss)==set(ps),"bad regime roster")
        for routes in poss.values():
            require(type(routes) is dict and set(routes)==set(ROUTES),"missing route")
            for z in routes.values():
                require(type(z) is dict and set(z)=={"authority","veto","penalty","requirements","cost","source_ref"},"bad route")
                require(z["authority"] in ("successor","ancestor","unknown") and z["veto"] in ("none","ancestor","unknown")
                    and z["penalty"] in ("none","reported","unknown") and type(z["cost"]) is int and 0<=z["cost"]<=100,"bad constraint")
                stock=_stock(z["requirements"]);require(bool(stock) and MARKER not in stock and not any(k.startswith("headroom:") for k in stock),"bad prerequisites")
                ref(z["source_ref"])
    regimes={}
    for a in POLICIES:
        regimes[a]={g:{q:{n:route(old["stocks"][g],old["recipes"],old["budget"]-old["costs"][a],z)
            for n,z in rs.items()} for q,rs in poss.items()} for g,poss in c["regimes"].items()}
    models={}
    for m in args[7]:
        if m.model_id not in p["reports"]:continue
        rows={}
        for a,iv in POLICIES.items():
            t={q:{n:{k:F(0) for k in ("resource","open","constrained","unknown")} for n in ROUTES} for q in ps}
            all_open={q:F(0) for q in ps}
            for state,w in m.exogenous_distribution.items():
                if not w:continue
                point=replace(m,exogenous_distribution={s:F(s==state) for s in m.exogenous_distribution})
                g=str(dict(zip(V,next(iter(point.distribution(V,iv)))))["C1"])
                for q,rs in regimes[a][g].items():
                    for n,z in rs.items():
                        if z["resource_witness"] is not None:t[q][n]["resource"]+=w
                        if z["status"]=="ROUTE_AVAILABLE_IN_CONTRACT":t[q][n]["open"]+=w
                        if z["blockers"]:t[q][n]["constrained"]+=w
                        if z["unknown"]:t[q][n]["unknown"]+=w
                    if all(z["status"]=="ROUTE_AVAILABLE_IN_CONTRACT" for z in rs.values()):all_open[q]+=w
            rows[a]={"routes":{q:{n:{k:str(v) for k,v in z.items()} for n,z in rs.items()} for q,rs in t.items()},
                "all_routes_individually_open":{q:str(v) for q,v in all_open.items()}}
        models[m.model_id]=rows
    summaries={}
    for a in POLICIES:
        summaries[a]={"possibilities":{q:{"routes":{n:{k:bounds([F(m[a]["routes"][q][n][k]) for m in models.values()])
            for k in ("resource","open","constrained","unknown")} for n in ROUTES},
            "all_routes_individually_open":bounds([F(m[a]["all_routes_individually_open"][q]) for m in models.values()])} for q in ps},
            "parent_permissions":deepcopy(old["permissions"][a]),"parent_status":p["assessments"][a]["status"]}
    out={"schema":SCHEMA,"parent_sha256":op,"contract":c,"regime_reports":regimes,"model_reports":models,"summaries":summaries,
        "unrepresented":deepcopy(r["unrepresented"]),"missing_world_arms":deepcopy(r["missing_world_arms"]),
        "scope":"DECLARED_HYPOTHETICAL_ROUTE_CONTRACTS_ONLY","formation_probability":"NOT_ESTIMATED",
        "future_identity":"NOT_INFERRED","future_values":"NOT_INFERRED","joint_reachability":"NOT_ESTABLISHED",
        "unknown_and_constrained_may_overlap":True,"creation_required":False,"selected_policy":None,"action_authorized":False}
    return {"record":out,"sha256":digest(out)}
