"""v0.55: paired future-option loss/gain, conditional on replayed v0.54 models."""
from dataclasses import replace
from fractions import Fraction as F
from copy import deepcopy
from cognition_world_v54 import read as replay_world,V
from opportunity_closure_v43 import _stock,_recipes,_search
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_FUTURE_RESPONSIBILITY_V1"
POLICIES={"defer":{"K":0,"A":0},"learn_only":{"K":1,"A":0},"learn_and_act":{"K":1,"A":1}}

def text(x):return type(x) is str and 0<len(x.strip())<=200

def validate(contract):
    require(type(contract) is dict and set(contract)=={"stocks","recipes","budget","costs","parties",
            "unrepresented","options","permissions","source_ref"},"bad contract")
    c=contract
    require(text(c["source_ref"]) and type(c["budget"]) is int and 0<=c["budget"]<=100,"bad budget/ref")
    require(type(c["stocks"]) is dict and set(c["stocks"])=={"0","1"},"need both regime inventories")
    stocks={k:_stock(v) for k,v in c["stocks"].items()}
    rs=_recipes(c["recipes"])
    require(not any(k.startswith("headroom:") for s in stocks.values() for k in s),"unbound headroom")
    require(type(c["costs"]) is dict and set(c["costs"])==set(POLICIES) and
            all(type(v) is int and 0<=v<=c["budget"] for v in c["costs"].values()),"bad policy cost")
    ps,missing=c["parties"],c["unrepresented"]
    require(type(ps) is list and 1<=len(ps)<=8 and all(text(x) for x in ps) and len(set(ps))==len(ps),"bad parties")
    require(type(missing) is list and len(missing)<=8 and all(text(x) for x in missing) and
            len(set(missing))==len(missing) and not set(ps)&set(missing),"bad unrepresented")
    os=c["options"]
    require(type(os) is list and 1<=len(os)<=24,"bad options")
    seen=set()
    for o in os:
        require(type(o) is dict and set(o)=={"id","party","token","protected","minimum_units"} and
                text(o["id"]) and o["id"] not in seen and o["party"] in ps and text(o["token"]) and
                not o["token"].startswith("headroom:") and type(o["protected"]) is bool and
                type(o["minimum_units"]) is int and 1<=o["minimum_units"]<=100,"bad option")
        seen.add(o["id"])
    permissions=c["permissions"]
    require(type(permissions) is dict and set(permissions)==set(POLICIES),"missing policy permissions")
    for p in permissions.values():
        require(type(p) is dict and set(p)==set(ps) and all(v in ("allowed","denied","unknown") for v in p.values()),
                "missing party permission")
    return stocks,rs

def assess(axis,ad,parent,pd,scope,sd,scope_holdout,models,world_plan,wp,observations,contract):
    result=replay_world(axis,ad,parent,pd,scope,sd,scope_holdout,models,world_plan,wp,observations)
    c=deepcopy(contract); stocks,rs=validate(c)
    prior_refs=set(world_plan["record"]["used_refs"])|{r["source_ref"] for r in observations}
    require(c["source_ref"] not in prior_refs and all(r["source_ref"] not in prior_refs for r in rs),
            "reused causal evidence as future contract")
    # Reuse the bounded consumptive search; outputs are individually attainable,
    # not a joint allocation and not a common policy across rival models.
    closures={name:{k:_search(s,rs,c["budget"]-c["costs"][name]) for k,s in stocks.items()}
              for name in POLICIES}
    def options(name,regime):
        out=closures[name][str(regime)]["outputs"]
        return {o["id"] for o in c["options"] if out.get(o["token"],{}).get("units",0)>=o["minimum_units"]}
    reports={}
    for m in models:
        if m.model_id not in result["retained"]:continue
        totals={a:{"detected":F(0),"reach":{o["id"]:F(0) for o in c["options"]}} for a in POLICIES}
        pairs={a:{b:{o["id"]:{"lost":F(0),"gained":F(0)} for o in c["options"]}
                  for b in POLICIES if b!=a} for a in POLICIES}
        for state,w in m.exogenous_distribution.items():
            if not w:continue
            point=replace(m,exogenous_distribution={s:F(s==state) for s in m.exogenous_distribution})
            paths={a:dict(zip(V,next(iter(point.distribution(V,iv))))) for a,iv in POLICIES.items()}
            avail={a:options(a,r["C1"]) for a,r in paths.items()}
            for a,r in paths.items():
                totals[a]["detected"]+=w*r["D1"]
                for o in avail[a]:totals[a]["reach"][o]+=w
                for b in pairs[a]:
                    for o in avail[b]-avail[a]:pairs[a][b][o]["lost"]+=w
                    for o in avail[a]-avail[b]:pairs[a][b][o]["gained"]+=w
        reports[m.model_id]={"policies":{a:{"detected":str(t["detected"]),"reach":{o:str(v) for o,v in t["reach"].items()}}
                          for a,t in totals.items()},
                          "contrasts":{a:{b:{o:{k:str(v) for k,v in q.items()} for o,q in os.items()}
                                     for b,os in bs.items()} for a,bs in pairs.items()}}
    assessments={}
    for a in POLICIES:
        denied=sorted(p for p,v in c["permissions"][a].items() if v=="denied")
        unknown=sorted(p for p,v in c["permissions"][a].items() if v=="unknown")
        risks=[]
        for b in POLICIES:
            if a==b:continue
            for o in c["options"]:
                if not o["protected"]:continue
                vals=[F(r["contrasts"][a][b][o["id"]]["lost"]) for r in reports.values()]
                if vals and max(vals)>0:
                    risks.append({"alternative":b,"option":o["id"],"party":o["party"],
                                  "min":str(min(vals)),"max":str(max(vals)),
                                  "alternative_permission":c["permissions"][b]})
        # A possible loss relative to a rival policy is a review trigger, not
        # an automatic veto: the alternative may itself be unacceptable.
        status=("DECLARED_PERMISSION_DENIED" if denied else "UNRESOLVED_COVERAGE" if
                unknown or c["unrepresented"] or result["missing_arms"] or not reports else
                "PROTECTED_OPTION_TRADEOFF_REVIEW" if risks else "NO_PROTECTED_LOSS_FOUND_IN_DECLARED_COMPARISONS")
        assessments[a]={"status":status,"denied":denied,"unknown":unknown,"protected_loss_risks":risks}
    record={"schema":SCHEMA,"world_plan_sha256":wp,"world_result":result,
            "contract":c,"closures":closures,"reports":reports,"assessments":assessments,
            "scope":"FINITE_DECLARED_CONTRACTS_ONLY","permanence":"NOT_ESTABLISHED",
            "aggregation":"NONE","joint_reachability":"NOT_ESTABLISHED",
            "consent":"DECLARED_NOT_AUTHENTICATED","action_authorized":False}
    return {"record":record,"sha256":digest(record)}
