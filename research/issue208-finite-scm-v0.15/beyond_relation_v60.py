"""v0.60: downstream contribution without donor contact, credit or identity disclosure."""
from copy import deepcopy
from opportunity_closure_v43 import discover,evaluate as check_trace,_stock,_recipes,_search
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_BEYOND_RELATION_V1"
GATES=("donor_contact","mandatory_credit","recipient_identity","reciprocity")
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=200

def assess(parent,pin,option,trace,contract):
    p=parent["record"]
    require(pin==parent["sha256"]==digest(p) and discover(p["sources"],p["inventory"],p["recipes"],
        budget=p["budget"],independence_ref=p["independence_ref"])==parent,"parent replay mismatch")
    q=check_trace(parent,pin,option,trace)
    require(q["record"]["status"]=="DECLARED_TRACE_MATCHES_OPPORTUNITY","source trace not qualified")
    op=next(x for x in p["opportunities"] if x["id"]==option)
    c=deepcopy(contract)
    require(type(c) is dict and set(c)=={"source_ref","inventory","units","budget","recipes","gates","cohorts",
        "unrepresented","release_permission"},"bad downstream contract")
    require(text(c["source_ref"]) and type(c["units"]) is int and 1<=c["units"]<=op["after_units"]-op["before_units"]
            and type(c["budget"]) is int and 0<=c["budget"]<=100,"bad incremental resource/budget")
    require(c["release_permission"] in ("allowed","denied","unknown"),"bad release permission")
    inventory=_stock(c["inventory"]);recipes=_recipes(c["recipes"])
    require(not any(k.startswith("headroom:") for k in inventory),"unbound headroom")
    require(not any(k.startswith("headroom:") for r in recipes for k in r["requires"]),"unbound recipe input")
    ids={r["id"] for r in recipes};gates=c["gates"]
    require(type(gates) is dict and set(gates)==ids,"missing gate coverage")
    for g in gates.values():
        require(type(g) is dict and set(g)==set(GATES) and all(v is None or type(v) is bool for v in g.values()),"bad gate")
    cohorts=c["cohorts"];missing=c["unrepresented"]
    require(type(cohorts) is list and 1<=len(cohorts)<=8,"cohort bound")
    names=set();outputs=set()
    for z in cohorts:
        require(type(z) is dict and set(z)=={"id","output","minimum_units","access","refusal","source_ref"}
                and text(z["id"]) and z["id"] not in names and text(z["output"]) and z["output"]!=op["output"]
                and z["output"] not in outputs and not z["output"].startswith("headroom:")
                and type(z["minimum_units"]) is int and 1<=z["minimum_units"]<=100
                and z["access"] in ("allowed","denied","unknown") and z["refusal"] in ("free","restricted","unknown")
                and text(z["source_ref"]),"bad cohort")
        names.add(z["id"]);outputs.add(z["output"])
    require(type(missing) is list and len(missing)<=16 and all(text(x) for x in missing)
            and len(set(missing))==len(missing) and not names&set(missing),"bad missing roster")
    upstream={p["independence_ref"],trace["source_ref"]}|{r["source_ref"] for r in p["recipes"]}
    for s in p["origin_contracts"]:upstream.add(s["deployment_ref"]);upstream.update(s["source_refs"])
    refs=[c["source_ref"]]+[r["source_ref"] for r in recipes]+[z["source_ref"] for z in cohorts]
    require(len(set(refs))==len(refs) and not set(refs)&upstream,"reused reference")
    expanded=dict(inventory);expanded[op["output"]]=expanded.get(op["output"],0)+c["units"]
    require(expanded[op["output"]]<=100,"inventory bound")
    def run(stock,unavailable):
        eligible=[r for r in recipes if all(v is not None and (not v or k not in unavailable)
                                            for k,v in gates[r["id"]].items())]
        return _search(stock,eligible,c["budget"])
    # No new search engine; ablate dependency gates and added stock separately.
    scenarios={"full":run(expanded,set()),"no_contact":run(expanded,{"donor_contact"}),
        "no_credit":run(expanded,{"mandatory_credit"}),"no_identity":run(expanded,{"recipient_identity"}),
        "no_reciprocity":run(expanded,{"reciprocity"}),"independent":run(expanded,set(GATES)),
        "independent_without_contribution":run(inventory,set(GATES))}
    unknown_gates=sorted(k for k,g in gates.items() if None in g.values())
    rows=[]
    for z in cohorts:
        def get(k):return scenarios[k]["outputs"].get(z["output"],{"units":0,"cost":None,"trace":[]})
        read={k:get(k) for k in scenarios}
        a,b=read["independent"]["units"],read["independent_without_contribution"]["units"]
        status=("DECLARED_ACCESS_OR_REFUSAL_CONSTRAINT" if z["access"]=="denied" or z["refusal"]=="restricted" else
                "UNRESOLVED_ACCESS_OR_REFUSAL" if z["access"]=="unknown" or z["refusal"]=="unknown" else
                "CONDITIONAL_INDEPENDENT_INCREMENT" if a>=z["minimum_units"] and a>b else
                "UNRESOLVED_GATE_COVERAGE" if unknown_gates else
                "NO_INCREMENT_OVER_INDEPENDENT_BASELINE" if a<=b and a>=z["minimum_units"] else
                "DEPENDENCY_LIMITED_IN_DECLARED_SEARCH" if read["full"]["units"]>=z["minimum_units"] else
                "NO_QUALIFIED_OUTPUT_IN_DECLARED_SEARCH")
        rows.append({"cohort":z["id"],"output":z["output"],"readouts":read,
            "independent_increment":a-b,"status":status})
    status=("DECLARED_RELEASE_DENIED" if c["release_permission"]=="denied" else
            "UNRESOLVED_COVERAGE" if c["release_permission"]=="unknown" or missing or unknown_gates or
                any(r["status"].startswith("UNRESOLVED") for r in rows) else
            "CONDITIONAL_BEYOND_RELATION_WITNESS" if any(r["status"]=="CONDITIONAL_INDEPENDENT_INCREMENT" for r in rows)
            else "NO_INDEPENDENT_CONTRIBUTION_WITNESS")
    return wrap({"schema":SCHEMA,"parent_sha256":pin,"option_id":option,"trace_sha256":q["sha256"],
        "contract":c,"scenarios":scenarios,"rows":rows,"status":status,"unknown_gate_recipes":unknown_gates,
        "scope":"DECLARED_FINITE_STOCK_AND_GATES_ONLY","cohort_outputs_jointly_realizable":"NOT_ESTABLISHED",
        "recipient_consent":"NOT_INFERRED","motive":"NOT_IDENTIFIED","future_value":"NOT_ESTABLISHED",
        "voluntary_attribution_permitted":True,"action_authorized":False})
