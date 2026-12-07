"""v0.71: audit forecast-relative opportunities from a shared design."""
from copy import deepcopy
from independent_legacy_v69 import assess as replay_legacy
from shared_future_v70 import assess as shared
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_UNPLANNED_SHARED_OPPORTUNITY_V1"
def text(x):return type(x) is str and 0<len(x.strip())<=200
def wrap(r):return {"record":r,"sha256":digest(r)}

def freeze(args,plan,ph,legacy,lh,parent,pin,contract,forecasts):
    p=parent["record"];old=p["contract"]
    require(pin==parent["sha256"]==digest(p) and replay_legacy(args,plan,ph,legacy,lh,p["branch"],old)==parent,"legacy replay mismatch")
    c=deepcopy(contract);fs=deepcopy(forecasts)
    require(type(c) is dict and set(c)=={"source_ref","parties","offers","procedures","recipes","gates","outputs","unrepresented"},"bad contract")
    ps=c["parties"]
    require(type(ps) is list and 2<=len(ps)<=8 and all(text(q) for q in ps) and len(set(ps))==len(ps)
        and "__joint__" not in ps,"bad roster")
    require(type(fs) is dict and set(fs)==set(ps)|{"__joint__"},"missing forecast")
    refs=set(plan["record"]["used_refs"])|{b["source_ref"] for b in legacy["record"]["branches"].values()}
    refs|={old["source_ref"]}|{x["source_ref"] for x in old["recipes"]}|{x["source_ref"] for x in old["routes"].values()}
    refs|={c["source_ref"]}|{x["source_ref"] for x in c["offers"].values()}|{x["source_ref"] for x in c["procedures"].values()}
    refs|={x["source_ref"] for x in c["recipes"]}|{x["source_ref"] for x in c["outputs"]}
    for z in fs.values():
        require(type(z) is dict and set(z)=={"anticipated","excluded","coverage","source_ref"} and
            z["coverage"] in ("declared_complete","partial") and text(z["source_ref"]) and z["source_ref"] not in refs,"bad forecast")
        refs.add(z["source_ref"])
        for key in ("anticipated","excluded"):
            a=z[key];require(type(a) is list and len(a)<=64 and all(text(x) for x in a) and len(set(a))==len(a),"bad forecast list")
        require(not set(z["anticipated"])&set(z["excluded"]),"contradictory forecast")
    # Freeze the entire declared grammar and forecasts, not a result. Full
    # shared input validation is delegated to the existing v0.70 evaluation.
    return wrap({"schema":SCHEMA,"parent_sha256":pin,"contract":c,"forecasts":fs,
        "used_refs":sorted(refs),"chronology":"DECLARED_NOT_AUTHENTICATED","action_authorized":False})

def evaluate(args,plan,ph,legacy,lh,parent,pin,frozen,fh):
    f=frozen["record"]
    require(fh==frozen["sha256"]==digest(f) and freeze(args,plan,ph,legacy,lh,parent,pin,f["contract"],f["forecasts"])==frozen,"forecast replay mismatch")
    c=f["contract"];old=parent["record"]["contract"]
    original=shared(args,plan,ph,legacy,lh,parent,pin,c)
    planned={x["token"] for x in c["outputs"]}
    # Enumerate every declared recipe output, not only user-nominated goals.
    # Reuse v0.70 search and permissions. Explicit bound, no truncation.
    tokens=planned|{t for x in old["recipes"]+c["recipes"] for t in x["produces"]}
    require(len(tokens)<=8,"output scope exceeds existing v0.70 bound")
    expanded=deepcopy(c);refs=set(f["used_refs"])
    for t in sorted(tokens-planned):
        ref="v71-derived:"+digest({"plan":fh,"token":t})
        require(ref not in refs,"derived reference collision");refs.add(ref)
        expanded["outputs"].append({"token":t,"minimum":1,"source_ref":ref})
    report=shared(args,plan,ph,legacy,lh,parent,pin,expanded)["record"]
    fs=f["forecasts"];rows=[]
    for z in report["rows"]:
        t=z["token"];yes=sorted(q for q,x in fs.items() if t in x["anticipated"])
        no=sorted(q for q,x in fs.items() if t in x["excluded"])
        missing=sorted(q for q,x in fs.items() if x["coverage"]=="partial" and t not in x["anticipated"] and t not in x["excluded"])
        goal=t in planned
        threshold=next(x["minimum"] for x in expanded["outputs"] if x["token"]==t)
        reached=z["full"]["units"]>=threshold
        if not reached:classification="NO_REACHABILITY_WITNESS"
        elif goal:classification="PLANNED_OUTPUT"
        elif yes:classification="ANTICIPATED_BY_AT_LEAST_ONE"
        elif missing:classification="FORECAST_COVERAGE_UNRESOLVED"
        elif no:classification="COUNTERFORECAST_OUTPUT_IN_DECLARED_SCOPE"
        else:classification="UNRECORDED_IN_DECLARED_FORECASTS"
        local=(reached and not goal and not yes and not missing and z["status"]=="CONDITIONAL_COMPLEMENTARITY")
        rows.append({"token":t,"classification":classification,"planned":goal,"positive_forecasts":yes,
            "negative_forecasts":no,"partial_unresolved":missing,"joint_witness":z,
            "conditional_unplanned_complementarity":local})
    return wrap({"schema":"ARIO_208_UNPLANNED_SHARED_OPPORTUNITY_RESULT_V1","plan_sha256":fh,
        "original_shared_result_sha256":original["sha256"],"expanded_shared_result":report,
        "rows":rows,"inherited_status":report["status"],
        "unrepresented":deepcopy(report["unrepresented_parent"]),"unmodeled":deepcopy(report["unmodeled_parent"]),
        "scope":"DECLARED_FINITE_RECIPE_GRAMMAR_AND_FORECASTS_ONLY",
        "actual_prior_imagination":"NOT_ESTABLISHED","forecast_chronology":"NOT_AUTHENTICATED",
        "independent_forecasts":"NOT_AUTHENTICATED","world_novelty":"NOT_ESTABLISHED",
        "open_ended_invention":"NOT_ESTABLISHED","selected_goal":None,"action_authorized":False})
