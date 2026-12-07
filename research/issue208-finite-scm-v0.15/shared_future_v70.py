"""v0.70: co-creation without inferred authority over another contributor."""
from copy import deepcopy
from independent_legacy_v69 import assess as replay_legacy,GATES
from opportunity_closure_v43 import _stock,_recipes,_search
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_SHARED_FUTURE_V1"
def text(x):return type(x) is str and 0<len(x.strip())<=200

def assess(args,plan,ph,legacy,lh,parent,pin,contract):
    p=parent["record"];old=p["contract"]
    require(pin==parent["sha256"]==digest(p) and replay_legacy(args,plan,ph,legacy,lh,p["branch"],old)==parent,"parent replay mismatch")
    c=deepcopy(contract)
    require(type(c) is dict and set(c)=={"source_ref","parties","offers","procedures","recipes","gates","outputs","unrepresented"},"bad contract")
    refs=set(plan["record"]["used_refs"])|{x["source_ref"] for x in legacy["record"]["branches"].values()}
    refs|={old["source_ref"]}|{x["source_ref"] for x in old["recipes"]}|{x["source_ref"] for x in old["routes"].values()}
    def ref(x):
        require(text(x) and x not in refs,"reused reference");refs.add(x)
    ref(c["source_ref"]);ps=c["parties"]
    require(type(ps) is list and 2<=len(ps)<=8 and all(text(x) for x in ps) and len(set(ps))==len(ps)
        and not set(ps)&set(p["unrepresented_parent"]),"bad roster")
    require(type(c["unrepresented"]) is list and len(c["unrepresented"])<=16 and all(text(x) for x in c["unrepresented"])
        and len(set(c["unrepresented"]))==len(c["unrepresented"]) and not set(ps)&set(c["unrepresented"]),"bad missing roster")
    base={}
    for k in ("community","transferred"):
        for t,v in old["stocks"][k].items():base[t]=base.get(t,0)+v
    base=_stock(base);tokens=set(base)|set(old["stocks"]["creator_held"])
    require(type(c["offers"]) is dict and set(c["offers"])==set(ps),"missing offer")
    for o in c["offers"].values():
        require(type(o) is dict and set(o)=={"stock","release","attribution","source_ref"} and
            o["release"] in ("allowed","denied","unknown") and o["attribution"] in ("named","anonymous","unknown"),"bad offer")
        s=_stock(o["stock"]);require(not set(s)&tokens and not any(k.startswith("headroom:") or k=="__successor_route__" for k in s),"overlapping or reserved contribution token")
        tokens|=set(s);ref(o["source_ref"])
    require(type(c["procedures"]) is dict and set(c["procedures"])==set(ps),"missing procedure")
    for z in c["procedures"].values():
        require(type(z) is dict and set(z)=={"project_access","exit","dissent","personal_authority","source_ref"} and
            z["project_access"] in ("allowed","denied","unknown") and z["exit"] in ("free","restricted","unknown") and
            z["dissent"] in ("free","restricted","unknown") and z["personal_authority"] in ("self","other","unknown"),"bad procedure")
        ref(z["source_ref"])
    new=_recipes(c["recipes"]);orig=_recipes(old["recipes"])
    require(len(new)+len(orig)<=10 and not {x["id"] for x in new}&{x["id"] for x in orig},"combined recipe bound or collision")
    require(type(c["gates"]) is dict and set(c["gates"])=={x["id"] for x in new},"missing recipe gates")
    for x in new:
        ref(x["source_ref"])
        require(not any(k.startswith("headroom:") or k=="__successor_route__" for k in (*x["requires"],*x["produces"])),"reserved recipe")
        g=c["gates"][x["id"]]
        require(type(g) is dict and set(g)==set(GATES) and all(v is None or type(v) is bool for v in g.values()),"bad gates")
    allg={**old["gates"],**c["gates"]}
    eligible=[x for x in orig+new if all(v is False for v in allg[x["id"]].values())]
    require(type(c["outputs"]) is list and 1<=len(c["outputs"])<=8,"output bound")
    ids=set()
    for z in c["outputs"]:
        require(type(z) is dict and set(z)=={"token","minimum","source_ref"} and text(z["token"]) and z["token"] not in ids
            and type(z["minimum"]) is int and 1<=z["minimum"]<=100 and not z["token"].startswith("headroom:") and z["token"]!="__successor_route__","bad output")
        ids.add(z["token"]);ref(z["source_ref"])
    offered={q for q,o in c["offers"].items() if o["release"]=="allowed"}
    def run(group):
        s=dict(base)
        for q in group:
            s.update(c["offers"][q]["stock"])
        return _search(_stock(s),eligible,old["budget"])
    full=run(offered);common=run(set())
    solo={q:run({q}&offered) for q in ps};removed={q:run(offered-{q}) for q in ps}
    rows=[]
    for z in c["outputs"]:
        t=z["token"]
        def get(r):return r["outputs"].get(t,{"units":0,"cost":None,"trace":[]})
        f=get(full);b=get(common);s={q:get(v) for q,v in solo.items()};d={q:get(v) for q,v in removed.items()}
        necessary=sorted(q for q in offered if d[q]["units"]<f["units"])
        witness=f["units"]>=z["minimum"] and f["units"]>b["units"] and len(necessary)>=2 and all(v["units"]<f["units"] for v in s.values())
        rows.append({"token":t,"full":f,"baseline":b,"solo":s,"leave_one_out":d,"necessary_contributors":necessary,
            "status":"CONDITIONAL_COMPLEMENTARITY" if witness else "NO_COMPLEMENTARITY_WITNESS"})
    procedures={}
    for q,z in c["procedures"].items():
        blocked=[k for k,v in z.items() if k!="source_ref" and v in ("denied","restricted","other")]
        unknown=[k for k,v in z.items() if k!="source_ref" and v=="unknown"]
        procedures[q]={"blockers":blocked,"unknown":unknown,"status":"DECLARED_CONSTRAINT" if blocked else "UNRESOLVED" if unknown else "NO_DECLARED_CONSTRAINT_IN_SCOPE"}
    unresolved=bool(c["unrepresented"] or p["unrepresented_parent"] or p["unmodeled_parent"] or p["missing_world_arms"] or old["unrepresented"]
        or any(o["release"]=="unknown" for o in c["offers"].values()) or any(None in g.values() for g in allg.values())
        or any(z["unknown"] for z in procedures.values()))
    constrained=any(z["blockers"] for z in procedures.values())
    status=("PARENT_HANDOFF_UNRESOLVED" if p["branch_status"]!="CONDITIONAL_HANDOFF_WITNESS" else
        "DECLARED_PROCEDURAL_CONSTRAINT" if constrained else "UNRESOLVED_COVERAGE" if unresolved else
        "CONDITIONAL_SHARED_CONTRIBUTION" if any(x["status"]=="CONDITIONAL_COMPLEMENTARITY" for x in rows) else "NO_SHARED_WITNESS")
    r={"schema":SCHEMA,"parent_sha256":pin,"contract":c,"rows":rows,"procedures":procedures,"status":status,
       "parent_status":p["status"],"parent_permissions":deepcopy(p["parent_permissions"]),"unrepresented_parent":deepcopy(p["unrepresented_parent"]),
       "unmodeled_parent":deepcopy(p["unmodeled_parent"]),"missing_world_arms":deepcopy(p["missing_world_arms"]),
       "excluded_offers":sorted(set(ps)-offered),"scope":"DECLARED_STOCK_AND_PROCEDURE_CONTRACTS",
       "actual_independence":"NOT_ESTABLISHED","property_rights":"NOT_DETERMINED","consent":"NOT_AUTHENTICATED",
       "contribution_implies_personal_authority":False,"joint_output_execution":"NOT_ESTABLISHED",
       "forced_participation_authorized":False,"action_authorized":False}
    return {"record":r,"sha256":digest(r)}
