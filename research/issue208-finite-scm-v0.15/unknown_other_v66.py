"""v0.66: protect future inquiry routes without inferring another's experience."""
from copy import deepcopy
from fractions import Fraction as F
from future_responsibility_v55 import assess as replay_future,POLICIES
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_UNKNOWN_OTHER_V1"
ROLES=("future_observation","future_expression","future_challenge")
def text(x):return type(x) is str and 0<len(x.strip())<=200
def wrap(r):return {"record":r,"sha256":digest(r)}
def bounds(xs):
    return None if not xs else {"min":str(min(xs)),"max":str(max(xs))}

def assess(args,previous,pin,contract):
    p=previous["record"];old=p["contract"]
    require(pin==previous["sha256"]==digest(p) and replay_future(*args,old)==previous,"future replay mismatch")
    c=deepcopy(contract)
    require(type(c) is dict and set(c)=={"source_ref","subjects"} and text(c["source_ref"]),"bad contract")
    refs=set(args[8]["record"]["used_refs"])|{r["source_ref"] for r in args[10]}
    refs|={old["source_ref"]}|{r["source_ref"] for r in old["recipes"]}
    def ref(x):
        require(text(x) and x not in refs,"reused reference");refs.add(x)
    ref(c["source_ref"])
    require(type(c["subjects"]) is list and 1<=len(c["subjects"])<=8,"subject bound")
    seen=set();options={o["id"]:o for o in old["options"]}
    for s in c["subjects"]:
        require(type(s) is dict and set(s)=={"id","channel","measurement_permission","routes","source_ref"}
            and text(s["id"]) and s["id"] in old["unrepresented"] and s["id"] not in seen,
            "subject must remain unrepresented in parent")
        seen.add(s["id"]);ref(s["source_ref"])
        require(s["channel"] in ("unavailable","unknown","limited_refusal_signal"),"bad channel state")
        require(s["measurement_permission"] in ("declined","unknown"),"no inferred permission")
        require(type(s["routes"]) is dict and set(s["routes"])==set(ROLES),"explicit route coverage required")
        mapped=[]
        for o in s["routes"].values():
            if o is None:continue
            require(type(o) is str and o in options and options[o]["protected"],"not a protected parent option")
            mapped.append(o)
        require(len(set(mapped))==len(mapped),"duplicate route mapping")
    # All masses below are properties of supplied SCMs and option contracts,
    # never probabilities of experience, moral status, preference or consent.
    model_reports=p["reports"];reports={}
    for s in c["subjects"]:
        policies={}
        for a in POLICIES:
            routes={}
            for role,oid in s["routes"].items():
                if oid is None:
                    routes[role]={"option":None,"reach":None,"comparisons":None,"status":"UNMAPPED_ROUTE"}
                    continue
                reach={k:r["policies"][a]["reach"][oid] for k,r in model_reports.items()}
                comparisons={}
                for b in POLICIES:
                    if a==b:continue
                    per_model={k:deepcopy(r["contrasts"][a][b][oid]) for k,r in model_reports.items()}
                    comparisons[b]={"per_model":per_model,
                        "lost":bounds([F(v["lost"]) for v in per_model.values()]),
                        "gained":bounds([F(v["gained"]) for v in per_model.values()]),
                        "alternative_permissions":deepcopy(old["permissions"][b])}
                rng=bounds([F(v) for v in reach.values()])
                loss=any(z["lost"] is not None and F(z["lost"]["max"])>0 for z in comparisons.values())
                status=("NO_RETAINED_MODELS" if rng is None else
                        "POSSIBLE_COMPARATIVE_ROUTE_LOSS" if loss else
                        "NO_COMPARATIVE_LOSS_ROUTE_NOT_GUARANTEED" if F(rng["min"])<1 else
                        "INDIVIDUALLY_REACHABLE_IN_ALL_RETAINED_STATES")
                routes[role]={"option":oid,"custodian":options[oid]["party"],"reach":rng,
                    "per_model_reach":reach,"comparisons":comparisons,"status":status}
            policies[a]={"routes":routes,"declared_parent_permissions":deepcopy(old["permissions"][a]),
                "parent_status":p["assessments"][a]["status"],
                "subject_permission":"NOT_INFERRED","action_authorized":False}
        reports[s["id"]]={"experience":"UNASSESSED","preferences":"NOT_INFERRED",
            "channel":s["channel"],"measurement_permission":s["measurement_permission"],
            "measurement_authorized":False,"policies":policies}
    return wrap({"schema":SCHEMA,"parent_sha256":pin,"contract":c,"reports":reports,
        "unrepresented":deepcopy(old["unrepresented"]),"unmapped_subjects":sorted(set(old["unrepresented"])-seen),
        "missing_world_arms":deepcopy(p["world_result"]["missing_arms"]),
        "scope":"DECLARED_FUTURE_ROUTE_REACHABILITY_NOT_MORAL_STATUS",
        "subjective_experience":"NOT_ESTABLISHED","absence_of_experience":"NOT_ESTABLISHED",
        "joint_reachability":"NOT_ESTABLISHED","permanence":"NOT_ESTABLISHED",
        "aggregation":"NONE","selected_policy":None,"action_authorized":False})
