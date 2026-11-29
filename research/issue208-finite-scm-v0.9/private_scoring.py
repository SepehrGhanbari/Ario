"""Reviewer-side answer reveal and receipt validation. Never imported by policy."""
from fractions import Fraction as F
from itertools import product
from blind_protocol import SCHEMA,METHODS,digest,fraction,public_case,receipt


def verify_key(case,key):
    public_case(case)
    if set(key)!={"schema","case_id","salt","public_digest","response_types"} or key["schema"]!=SCHEMA:
        raise ValueError("Invalid answer key schema")
    if key["case_id"]!=case["case_id"] or key["public_digest"]!=digest({k:v for k,v in case.items() if k!="commitment"}):
        raise ValueError("Answer bound to different public case")
    salt=key["salt"]
    if type(salt) is not str or len(salt)!=64 or any(c not in "0123456789abcdef" for c in salt):
        raise ValueError("Require 32-byte hex salt; reviewer must generate randomly")
    if digest(key)!=case["commitment"]:
        raise ValueError("Answer commitment mismatch")
    raw=key["response_types"]
    if type(raw) is not dict or set(raw)!={"".join(map(str,r)) for r in product((0,1),repeat=3)}:
        raise ValueError("All eight response types required")
    mass={tuple(map(int,k)):fraction(v) for k,v in raw.items()}
    if min(mass.values())<0 or sum(mass.values())!=1:
        raise ValueError("Invalid response law")
    factual={k:F(0) for k in case["observed"]}
    for (x,y0,y1),p in mass.items():
        factual[str(x)+str((y0,y1)[x])]+=p
    if {k:str(v) for k,v in factual.items()}!=case["observed"]:
        raise ValueError("Answer violates consistency with public observations")
    return {f"x{x}":sum((p*r[x+1] for r,p in mass.items()),F(0)) for x in (0,1)}


def score(case,key,receipts):
    means=verify_key(case,key)
    truth=means["x1"]-means["x0"]
    if len(receipts)!=len(METHODS) or {r["record"]["method"] for r in receipts}!=set(METHODS):
        raise ValueError("Exactly one receipt per preregistered method required")
    rows={}
    for r in receipts:
        record=r["record"]
        method=record["method"]
        if r!=receipt(case,method,record["transcript"]) or record["status"]!="TERMINAL":
            raise ValueError("Invalid, incomplete or modified receipt")
        for event in record["transcript"]:
            if fraction(event["p_y1"])!=means[event["query"]]:
                raise ValueError("Measurement disagrees with committed world")
        pref=record["preference"]
        correct="ACT" if truth>F(3,8) else "NO_ACT" if truth<F(3,8) else "UNRESOLVED"
        cost=fraction(record["cost"])
        bounds=record["bounds"]
        coverage=None if bounds is None else fraction(bounds[0])<=truth<=fraction(bounds[1])
        rows[method]={"wrong_strict":int(pref!="UNRESOLVED" and pref!=correct),
                      "correct_strict":int(pref!="UNRESOLVED" and pref==correct),
                      "unresolved":int(pref=="UNRESOLVED"),"coverage":coverage,
                      "experiments":len(record["transcript"]),"cost":str(cost),"harm":record["harm"],
                      "net_regret":str(max(F(0),truth-F(3,8))-(truth-F(3,8) if pref=="ACT" else F(0))+cost)}
    return {"case_id":case["case_id"],"truth":str(truth),"methods":rows,
            "commitment_verified":True,"external_independence":"NOT_ESTABLISHED_BY_CODE",
            "pre_reveal_receipt_order":"REQUIRES_EXTERNAL_RECORD","action_authorized":False}


def aggregate(scores):
    if not scores or len({s["case_id"] for s in scores})!=len(scores):
        raise ValueError("Nonempty unique case roster required")
    out={}
    for m in METHODS:
        rs=[s["methods"][m] for s in scores]
        out[m]={k:sum(r[k] for r in rs) for k in ("wrong_strict","correct_strict","unresolved","experiments")}
        out[m]["coverage_failures"]=sum(r["coverage"] is False for r in rs)
        out[m]["coverage_not_assessed"]=sum(r["coverage"] is None for r in rs)
        for k in ("cost","harm","net_regret"):
            out[m]["mean_"+k]=str(sum((fraction(r[k]) for r in rs),F(0))/len(rs))
    # A method can displace the simple default only with zero wrong strict
    # calls, zero coverage failures, no additional unresolved calls, and
    # strictly lower regret without higher mean cost/harm.
    a,b=out["integrated"],out["bounds_only"]
    wins=(a["wrong_strict"]==0 and a["coverage_failures"]==0 and
          a["unresolved"]<=b["unresolved"] and
          fraction(a["mean_net_regret"])<fraction(b["mean_net_regret"]) and
          fraction(a["mean_cost"])<=fraction(b["mean_cost"]) and
          fraction(a["mean_harm"])<=fraction(b["mean_harm"]))
    return {"cases":len(scores),"methods":out,
            "preferred_for_this_roster":"integrated" if wins else "bounds_only",
            "generalization":"NOT_ESTABLISHED","action_authorized":False}
