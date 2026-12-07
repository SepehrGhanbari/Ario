"""v0.69: finite service continuation without ongoing creator dependencies."""
from copy import deepcopy
from criticizable_legacy_v68 import evaluate as replay_legacy, BRANCHES
from opportunity_closure_v43 import _stock,_recipes,_search
from successor_agency_v56 import route,MARKER
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_INDEPENDENT_LEGACY_V1"
ROLES=("use","maintain","recover","extend")
GATES=("creator_runtime","creator_approval","creator_secret")
def text(x):return type(x) is str and 0<len(x.strip())<=200

def assess(args,plan,ph,previous,pin,branch,contract):
    p=previous["record"]
    require(pin==previous["sha256"]==digest(p) and replay_legacy(*args,plan,ph,p["branches"])==previous,"legacy replay mismatch")
    require(branch in BRANCHES,"unknown branch")
    c=deepcopy(contract)
    require(type(c) is dict and set(c)=={"source_ref","stocks","recipes","gates","budget","routes","unrepresented"},"bad contract")
    refs=set(plan["record"]["used_refs"])|{b["source_ref"] for b in p["branches"].values()}
    def ref(x):
        require(text(x) and x not in refs,"reused reference");refs.add(x)
    ref(c["source_ref"])
    require(type(c["budget"]) is int and 0<=c["budget"]<=100,"bad budget")
    require(type(c["stocks"]) is dict and set(c["stocks"])=={"community","transferred","creator_held"},"bad stock partition")
    stocks={k:_stock(v) for k,v in c["stocks"].items()}
    require(not any(k.startswith("headroom:") or k==MARKER for s in stocks.values() for k in s),"reserved stock")
    recipes=_recipes(c["recipes"])
    for x in recipes:
        require(x["id"]!=MARKER and MARKER not in x["requires"] and MARKER not in x["produces"]
            and not any(k.startswith("headroom:") for k in x["requires"]),"reserved recipe")
        ref(x["source_ref"])
    gates=c["gates"]
    require(type(gates) is dict and set(gates)=={x["id"] for x in recipes},"missing gate coverage")
    for g in gates.values():
        require(type(g) is dict and set(g)==set(GATES) and all(v is None or type(v) is bool for v in g.values()),"bad gate")
    require(type(c["routes"]) is dict and set(c["routes"])==set(ROLES),"missing continuation route")
    for z in c["routes"].values():
        require(type(z) is dict and set(z)=={"requirements","permission","source_ref"} and z["permission"] in ("allowed","denied","unknown"),"bad route")
        stock=_stock(z["requirements"])
        require(bool(stock) and MARKER not in stock and not any(k.startswith("headroom:") for k in stock),"bad bundle")
        ref(z["source_ref"])
    missing=c["unrepresented"]
    require(type(missing) is list and len(missing)<=16 and all(text(x) for x in missing) and len(set(missing))==len(missing),"bad coverage")
    def inventory(names):
        s={}
        for n in names:
            for k,v in stocks[n].items():s[k]=s.get(k,0)+v
        return _stock(s)
    def eligible(unavailable):
        return [r for r in recipes if all(v is not None and (not v or k not in unavailable) for k,v in gates[r["id"]].items())]
    arms={"creator_available":(inventory(stocks),set()),
        "creator_unavailable":(inventory(("community","transferred")),set(GATES)),
        "without_transferred_legacy":(inventory(("community",)),set(GATES))}
    for g in GATES:arms["without_"+g]=(inventory(stocks),{g})
    # Route() adds a terminal recipe to require an actual simultaneous
    # prerequisite bundle. Its witness does not imply permission or use.
    reports={}
    for n,z in c["routes"].items():
        read={}
        for a,(s,unavailable) in arms.items():
            v=route(s,eligible(unavailable),c["budget"],{"requirements":z["requirements"],"cost":0,
                "authority":"successor","veto":"none","penalty":"none"})
            read[a]=v["resource_witness"]
        if z["permission"]=="denied":status="DECLARED_PERMISSION_DENIED"
        elif z["permission"]=="unknown":status="PERMISSION_UNRESOLVED"
        elif read["creator_unavailable"] is not None:
            status=("INDEPENDENT_ROUTE_WITHOUT_LEGACY_TOO" if read["without_transferred_legacy"] is not None
                    else "CONDITIONAL_TRANSFERRED_LEGACY_ROUTE")
        elif any(None in g.values() for g in gates.values()):status="UNRESOLVED_GATE_COVERAGE"
        elif read["creator_available"] is not None:status="CREATOR_DEPENDENT_IN_DECLARED_SCOPE"
        else:status="NO_RESOURCE_WITNESS_IN_DECLARED_SCOPE"
        reports[n]={"status":status,"permission":z["permission"],"witnesses":read}
    branch_status=p["reports"][branch]["status"]
    positive={"INDEPENDENT_ROUTE_WITHOUT_LEGACY_TOO","CONDITIONAL_TRANSFERRED_LEGACY_ROUTE"}
    unknown=sorted(k for k,g in gates.items() if None in g.values())
    status=("HISTORICAL_HANDOFF_UNRESOLVED" if branch_status!="CONDITIONAL_HANDOFF_WITNESS" else
        "UNRESOLVED_COVERAGE" if missing or unknown or p["unrepresented"] or p["unmodeled"] or p["missing_world_arms"]
            or any(x["status"] in ("PERMISSION_UNRESOLVED","UNRESOLVED_GATE_COVERAGE") for x in reports.values()) else
        "CONDITIONAL_INDEPENDENT_CONTINUATION" if all(x["status"] in positive for x in reports.values()) else
        "CONTINUATION_LIMITS_RETAINED")
    # Local witnesses remain visible even if the larger scope is incomplete.
    r={"schema":SCHEMA,"previous_sha256":pin,"branch":branch,"branch_status":branch_status,
        "contract":c,"reports":reports,"status":status,"unknown_gate_recipes":unknown,
        "unrepresented_parent":deepcopy(p["unrepresented"]),"unmodeled_parent":deepcopy(p["unmodeled"]),
        "missing_world_arms":deepcopy(p["missing_world_arms"]),
        "parent_permissions":deepcopy(p["parent_permissions"]),"parent_routes":deepcopy(p["parent_routes"]),
        "scope":"DECLARED_FINITE_STOCK_AND_GATES_ONLY","permanent_continuity":"NOT_ESTABLISHED",
        "actual_independence":"NOT_ESTABLISHED","joint_route_execution":"NOT_ESTABLISHED",
        "creator_worth":"NOT_ASSESSED","creator_removal_required":False,
        "shutdown_authorized":False,"action_authorized":False}
    return {"record":r,"sha256":digest(r)}
