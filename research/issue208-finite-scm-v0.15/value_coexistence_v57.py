"""v0.57: compare coexistence with uniformity without replacing negotiation."""
from copy import deepcopy
from negotiation_v30 import negotiate,_condition,_matches
from shared_principles_v37 import _current
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_VALUE_COEXISTENCE_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=200

def assess(problem,contract):
    n=negotiate(problem);r=n["record"];dims=problem["dimensions"]
    parties=sorted(problem["parties"])
    c=deepcopy(contract)
    require(type(c) is dict and set(c)=={"value_features","safeguards","contributions","source_ref"},"bad contract")
    require(text(c["source_ref"]),"bad source")
    vf=c["value_features"]
    require(type(vf) is dict and set(vf)==set(parties) and
            all(type(v) is str and v in dims and v!=problem["cost_feature"] for v in vf.values())
            and len(set(vf.values()))==len(parties),"separate value dimensions required")
    require(all(set(dims[v])==set(dims[vf[parties[0]]]) for v in vf.values()),"need declared comparable categories")
    original={p:problem["parties"][p]["proposal"][v] for p,v in vf.items()}
    require(len(set(original.values()))>=2,"no declared value difference")
    ss=c["safeguards"]
    require(type(ss) is dict and set(ss)==set(parties),"incomplete safeguards")
    refs={c["source_ref"]}
    for p in parties:
        require(type(ss[p]) is dict and set(ss[p])=={"harm","exit","challenge"},"missing safeguard")
        for s in ss[p].values():
            require(type(s) is dict and set(s)=={"rule","source_ref"} and text(s["source_ref"]) and
                    s["source_ref"] not in refs,"bad safeguard source")
            refs.add(s["source_ref"])
            if s["rule"] is not None:_condition(s["rule"],dims,global_rule=True)
    caps={x["capability_id"] for x in problem.get("capability_costs",[])}
    owners=c["contributions"]
    require(type(owners) is dict and set(owners)<=caps and all(v in parties for v in owners.values()),"bad contribution scope")
    rows=[]
    for x in r["assessments"]:
        cfg=x["config"]
        values={p:cfg[v] for p,v in vf.items()}
        guards={p:{k:None if s["rule"] is None else _matches(s["rule"],cfg)
                   for k,s in ss[p].items()} for p in parties}
        outcomes=[v for g in guards.values() for v in g.values()]
        eligible=x["feasible_for_all"] and all(v is True for v in outcomes)
        rows.append({"id":x["id"],"config":cfg,"cost":x["cost"],"values":values,
                     "preserves_all_declared_values":values==original,
                     "uniform_values":len(set(values.values()))==1,
                     "negotiation_feasible":x["feasible_for_all"],"safeguards":guards,
                     "safeguard_status":"VIOLATION" if False in outcomes else "UNKNOWN" if None in outcomes else "MATCH",
                     "eligible":eligible,"capabilities":x["selected_capabilities"],
                     "satisfied_needs":{p:sorted(a["id"] for a in x["parties"][p]["need_results"] if a["satisfied"]) for p in parties}})
    preserve=[x for x in rows if x["eligible"] and x["preserves_all_declared_values"]]
    uniform=[x for x in rows if x["eligible"] and x["uniform_values"]]
    def covers(a,b):
        return a["cost"]<=b["cost"] and all(set(a["satisfied_needs"][p])>=set(b["satisfied_needs"][p]) for p in parties)
    # Reoptimized leave-contributor-out controls; same needs, values and guards.
    certs=[]
    for x in preserve:
        used={owners[k] for k in x["capabilities"] if k in owners}
        if len(used)<2:continue
        removed={p:[y["id"] for y in preserve if covers(y,x) and
                     not any(owners.get(k)==p for k in y["capabilities"])] for p in sorted(used)}
        if all(not v for v in removed.values()):
            certs.append({"id":x["id"],"contributors":sorted(used),"no_worse_substitutes":removed})
    status=("INCOMPLETE_REPRESENTATION" if problem["unrepresented"] else
            "COEXISTENCE_CANDIDATES" if preserve else
            "UNRESOLVED_SAFEGUARDS" if any(x["negotiation_feasible"] and x["preserves_all_declared_values"] and
                                         x["safeguard_status"]=="UNKNOWN" for x in rows) else
            "NO_VALUE_PRESERVING_SOLUTION_IN_DECLARED_SPACE")
    return wrap({"schema":SCHEMA,"problem":deepcopy(problem),"contract":c,"negotiation_sha256":n["sha256"],
                 "original_values":original,"rows":rows,"preserving_ids":[x["id"] for x in preserve],
                 "uniform_ids":[x["id"] for x in uniform],"complementarity":certs,
                 "status":status,"unrepresented":list(problem["unrepresented"]),
                 "scope":"DECLARED_CATEGORICAL_VALUES_AND_RULES_ONLY",
                 "aggregation":"NO_NEW_AGGREGATION_OR_SELECTION","harm":"NOT_EMPIRICALLY_ESTABLISHED",
                 "consent":"NOT_AUTHENTICATED","action_authorized":False})

def proposition(report,pin,option):
    r=report["record"]
    require(pin==report["sha256"]==digest(r) and assess(r["problem"],r["contract"])==report,"replay mismatch")
    require(option in r["preserving_ids"],"not a preserving candidate")
    return {"report_sha256":pin,"option_id":option,"scope":"COOPERATION_NOT_VALUE_ENDORSEMENT"}

def review(report,pin,option,histories):
    prop=proposition(report,pin,option);r=report["record"]
    states=_current(histories,sorted(r["original_values"]),"coexistence:"+option,digest(prop))
    values={x["state"] for x in states.values()}
    status=("DISSENT_RETAINED" if "DISSENT" in values else
            "DECLARED_COOPERATION_ENDORSEMENT" if values=={"DECLARED_ENDORSEMENT"} and not r["unrepresented"]
            else "REVIEW_UNRESOLVED")
    return wrap({"proposition":prop,"participants":states,"status":status,
                 "shared_values_required":False,"consent":"NOT_AUTHENTICATED","action_authorized":False})
