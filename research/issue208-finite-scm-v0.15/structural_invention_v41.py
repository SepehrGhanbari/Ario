"""Structural invention from resource conflicts, with explicit hypothetical contracts.

No deletion of immutable rules, no changes to need predicates, boundaries,
thresholds or global budget. Search is over declared independent resource banks.
"""
from copy import deepcopy
from itertools import product
from predictive_revision import digest
from negotiation_v30 import negotiate,_validate

SCHEMA="ARIO_208_STRUCTURAL_INVENTION_V1"
MAX_STRUCTURES=256
def _wrap(r):return {"record":r,"sha256":digest(r)}
def _feasible(result):return [x for x in result["record"]["assessments"] if x["feasible_for_all"]]
def _full(row):return all(n["satisfied"] for p in row["parties"].values() for n in p["need_results"])
def _summary(row):
    return {"id":row["id"],"config":row["config"],"cost":row["cost"],
            "fulfilled":{p:sorted(n["id"] for n in x["need_results"] if n["satisfied"]) for p,x in row["parties"].items()},
            "unfulfilled":{p:sorted(n["id"] for n in x["need_results"] if not n["satisfied"]) for p,x in row["parties"].items()},
            "all_needs_met":_full(row)}
def _validate_contract(p,c):
    if not isinstance(c,dict) or set(c)!={"rule_index","source_ref","assumption","resources"}:raise ValueError("Invalid structural contract")
    i=c["rule_index"]
    if type(i) is not int or not 0<=i<len(p["global_rules"]):raise ValueError("Invalid target rule")
    rule=p["global_rules"][i]
    if rule["op"]!="sum_lte" or p["cost_feature"] in rule["features"] or rule["value"]<0:
        raise ValueError("Only a nominated nonnegative shared-capacity rule is transformable")
    features=rule["features"]
    if any(any(v<0 for v in p["dimensions"][f]) for f in features):raise ValueError("Nonnegative resource demands required")
    if any(type(c[k]) is not str or not c[k].strip() for k in ("source_ref","assumption")):raise ValueError("Explicit contract provenance required")
    resources=c["resources"]
    if not isinstance(resources,list) or not 1<=len(resources)<=3:raise ValueError("Resource inventory bound")
    ids=set()
    for x in resources:
        if not isinstance(x,dict) or set(x)!={"id","capacity","cost","eligible_features","source_ref","independence"}:
            raise ValueError("Invalid resource")
        if any(type(x[k]) is not str or not x[k].strip() for k in ("id","source_ref","independence")) or x["id"] in ids or x["id"]=="original":
            raise ValueError("Invalid resource identity")
        ids.add(x["id"])
        if type(x["capacity"]) is not int or not 1<=x["capacity"]<=10000 or type(x["cost"]) is not int or not 0<=x["cost"]<=10000:
            raise ValueError("Invalid capacity or activation cost")
        es=x["eligible_features"]
        if not isinstance(es,list) or not es or any(type(f) is not str or f not in features for f in es) or len(set(es))!=len(es):
            raise ValueError("Invalid resource compatibility")
    if (1+len(resources))**len(features)>MAX_STRUCTURES:raise ValueError("Structural search bound")
    if len(p["dimensions"])>=8 or "structural_activation" in p["dimensions"]:raise ValueError("No room for explicit activation dimension")
    if any(x["capability_id"].startswith("structural:") for x in p.get("capability_costs",[])):
        raise ValueError("Reserved capability ID")
    return rule

def _partition_rule(features,capacity):
    if len(features)==1:return {"feature":features[0],"op":"lte","value":capacity}
    return {"op":"sum_lte","features":features,"value":capacity}

def _candidate(p,c,rule,assignment):
    bankmap={"original":{"capacity":rule["value"],"cost":0},**{x["id"]:x for x in c["resources"]}}
    groups={k:[f for f,b in zip(rule["features"],assignment) if b==k] for k in sorted(set(assignment))}
    used=[k for k in groups if k!="original"]
    # A split preserves the original bank rather than simply replacing it.
    if not used or "original" not in groups:return None
    if any(f not in bankmap[k]["eligible_features"] for k in used for f in groups[k]):return None
    q=deepcopy(p)
    replacement=[_partition_rule(fs,bankmap[k]["capacity"]) for k,fs in groups.items()]
    i=c["rule_index"]
    q["global_rules"][i:i+1]=replacement
    q["dimensions"]["structural_activation"]=[1]
    for party in q["parties"].values():party["proposal"]["structural_activation"]=1
    costs=q.setdefault("capability_costs",[])
    for k in used:costs.append({"feature":"structural_activation","value":1,"amount":bankmap[k]["cost"],"capability_id":"structural:"+k})
    # Assert explicit preservation of all normative predicates, evidence and budget.
    assert all({k:v for k,v in q["parties"][name].items() if k!="proposal"}==
               {k:v for k,v in p["parties"][name].items() if k!="proposal"} for name in p["parties"])
    assert q["budget"]==p["budget"] and q["evidence"]==p["evidence"] and q["unrepresented"]==p["unrepresented"]
    assert q["global_rules"][:i]==p["global_rules"][:i] and q["global_rules"][i+len(replacement):]==p["global_rules"][i+1:]
    z=negotiate(q);rows=_feasible(z)
    # Every accepted row still has all old predicates evaluated by the same solver.
    best=min(rows,key=lambda x:(not _full(x),x["cost"],x["id"])) if rows else None
    core={"allocation":groups,"replacement_rules":replacement,"activated_resources":used,
          "activation_cost":sum(bankmap[k]["cost"] for k in used)}
    return {**core,"id":digest(core),"solver_sha256":z["sha256"],"feasible_count":len(rows),
            "full_need_count":sum(_full(x) for x in rows),"example":_summary(best) if best else None,
            "assumption_status":"UNVERIFIED_INDEPENDENT_CAPACITY_CONTRACT"}

def invent(problem,contract):
    _validate(problem)
    rule=_validate_contract(problem,contract)
    base=negotiate(problem);base_rows=_feasible(base)
    # Diagnostic removal is NEVER offered as a feasible design.
    relaxed=deepcopy(problem);del relaxed["global_rules"][contract["rule_index"]]
    diagnostic=negotiate(relaxed);relaxed_rows=_feasible(diagnostic)
    structures=[]
    if not base_rows and relaxed_rows:
        banks=["original"]+sorted(x["id"] for x in contract["resources"])
        for a in product(banks,repeat=len(rule["features"])):
            s=_candidate(problem,contract,rule,a)
            if s is not None:structures.append(s)
    viable=[s for s in structures if s["feasible_count"]]
    viable.sort(key=lambda x:(not bool(x["full_need_count"]),x["example"]["cost"],x["id"]))
    selected=viable[0] if viable else None
    status=("BASELINE_ALREADY_FEASIBLE" if base_rows else
            "OTHER_CONFLICTS_REMAIN_AFTER_DIAGNOSTIC_REMOVAL" if not relaxed_rows else
            "NO_STRUCTURAL_SOLUTION_IN_DECLARED_GRAMMAR" if not viable else
            "PROVISIONAL_STRUCTURE_INCOMPLETE_COVERAGE" if problem["unrepresented"] else
            "HYPOTHETICAL_STRUCTURAL_SOLUTION")
    questions=[]
    if selected:
        questions=[{"resource_id":k,"question":"Can this separately supplied resource actually serve its assigned demands without sharing the original bottleneck, violating a boundary, or exceeding the declared cost?",
                    "assigned_features":selected["allocation"][k],"source_ref":next(x["source_ref"] for x in contract["resources"] if x["id"]==k)}
                   for k in selected["activated_resources"]]
    return _wrap({"schema":SCHEMA,"problem":deepcopy(problem),"contract":deepcopy(contract),
                  "baseline_sha256":base["sha256"],"baseline_feasible":len(base_rows),
                  "diagnostic":{"rule":rule,"feasible_without_rule":len(relaxed_rows),"sha256":diagnostic["sha256"],
                                "status":"DIAGNOSTIC_ONLY_NOT_A_SOLUTION"},
                  "structures":structures,"viable_count":len(viable),"selected":selected,
                  "status":status,"verification_questions":questions,
                  "scope":"DECLARED_FINITE_RESOURCE_PARTITIONS_ONLY",
                  "physical_feasibility":"NOT_VERIFIED","consent":"NOT_AUTHENTICATED","action_authorized":False})

def stress(model,h,new_contract):
    r=model["record"]
    if model["sha256"]!=h or digest(r)!=h or r["schema"]!=SCHEMA or invent(r["problem"],r["contract"])!=model:
        raise ValueError("Structural invention does not reproduce")
    # Stress the same resource mechanism, changing only its declared contract.
    if new_contract["rule_index"]!=r["contract"]["rule_index"]:raise ValueError("Different target rule")
    updated=invent(r["problem"],new_contract)
    old=r["selected"]
    matching=next((s for s in updated["record"]["structures"] if old and s["allocation"]==old["allocation"]),None)
    return _wrap({"schema":"ARIO_208_STRUCTURAL_STRESS_V1","prior_sha256":h,"updated":updated,
                  "prior_allocation":old["allocation"] if old else None,"prior_allocation_under_new_contract":matching,
                  "status":"PRIOR_STRUCTURE_FALSIFIED_IN_NEW_CONTRACT" if old and (not matching or not matching["feasible_count"]) else
                           "PRIOR_ALLOCATION_STILL_CONDITIONALLY_FEASIBLE" if old else "NO_PRIOR_STRUCTURE",
                  "action_authorized":False})
