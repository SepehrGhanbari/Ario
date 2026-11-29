"""Public-side protocol. Never import or accept the private answer key."""
import hashlib,json
from fractions import Fraction as F
from hypothesis import Evidence
from research_policy import public_step,interval,preference,BY_ID
from fixtures import m1_x_causes_y,m2_shared_cause

METHODS=("integrated","bounds_only","fixed_two","association")
SEEDS=(m1_x_causes_y(),m2_shared_cause())
SCHEMA="ARIO_208_BLIND_V1"


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")


def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()


def fraction(x):
    if type(x) is not str or len(x)>64:
        raise ValueError("Canonical rational string required")
    v=F(x)
    if str(v)!=x:
        raise ValueError("Noncanonical rational")
    return v


def valid_digest(x):
    return type(x) is str and len(x)==64 and all(c in "0123456789abcdef" for c in x)


def public_case(case):
    required={"schema","case_id","observed","cost_budget","harm_budget","commitment"}
    if set(case)!=required or case["schema"]!=SCHEMA:
        raise ValueError("Unexpected public fields/schema")
    if type(case["case_id"]) is not str or not 1<=len(case["case_id"])<=100:
        raise ValueError("Invalid case ID")
    if not valid_digest(case["commitment"]):
        raise ValueError("Invalid commitment")
    cb=fraction(case["cost_budget"])
    hb=case["harm_budget"]
    if not 0<=cb<=F(3,32) or type(hb) is not int or not 0<=hb<=2:
        raise ValueError("Invalid budget")
    obs=case["observed"]
    if type(obs) is not dict or set(obs)!={"00","01","10","11"}:
        raise ValueError("All four observation cells required")
    d={tuple(map(int,k)):fraction(v) for k,v in obs.items()}
    if min(d.values())<0 or sum(d.values())!=1:
        raise ValueError("Invalid observational law")
    if not 0<d[0,0]+d[0,1]<1:
        raise ValueError("Both treatment groups must have positive mass")
    return Evidence("initial",("X","Y"),(),{k:v for k,v in d.items() if v}),cb,hb


def next_step(case,method,transcript):
    """Replay from public inputs only. Return request or terminal receipt."""
    if method not in METHODS or type(transcript) is not list or len(transcript)>2:
        raise ValueError("Unknown method or invalid transcript")
    initial,cb,hb=public_case(case)
    e=[initial]
    c,h=F(0),F(0)
    previous=None
    revisions=[]
    for i in range(len(transcript)+1):
        bounds=interval(e)
        pref=preference(bounds)
        selected=None
        if method=="integrated":
            r=public_step(SEEDS,e,cb-c,hb-h,previous)
            previous=r["fit"]
            selected=r["selected"]
            revisions.append({"status":previous["status"],"models":len(previous["survivors"]),
                              "rejected":r["holdout_rejected"],"selection":r["selection_source"]})
        elif method=="association":
            d=initial.population
            means=[d.get((x,1),F(0))/sum(d.get((x,y),F(0)) for y in (0,1)) for x in (0,1)]
            diff=means[1]-means[0]
            pref="ACT" if diff>F(3,8) else "NO_ACT" if diff<F(3,8) else "UNRESOLVED"
            bounds=None
        elif method=="fixed_two" or pref=="UNRESOLVED":
            for name in ("x0","x1"):
                d=BY_ID[name]
                if d.intervention not in {z.intervention for z in e[1:]} and d.cost<=cb-c and d.harm<=hb-h:
                    selected=name
                    break
        if selected is not None:
            d=BY_ID[selected]
            if d.feasibility!="SYNTHETIC_FEASIBLE" or d.harm is None or d.cost>cb-c or d.harm>hb-h:
                raise ValueError("Ineligible request")
        if i==len(transcript):
            result={"schema":SCHEMA,"case_digest":digest(case),"method":method,
                    "transcript":transcript,"cost":str(c),"harm":str(h),
                    "bounds":None if bounds is None else [str(x) for x in bounds],
                    "preference":pref,"revision_trace":revisions,"action_authorized":False}
            if selected is None:
                result["status"]="TERMINAL"
            else:
                result.update(status="QUERY",query=selected)
            return result
        item=transcript[i]
        if type(item) is not dict or set(item)!={"query","p_y1"} or selected is None or item["query"]!=selected:
            raise ValueError("Transcript does not follow selected request")
        q=fraction(item["p_y1"])
        if not 0<=q<=1:
            raise ValueError("Invalid intervention mean")
        d=BY_ID[selected]
        e.append(Evidence(selected,("Y",),d.intervention,{(0,):1-q,(1,):q}))
        c+=d.cost;h+=d.harm


def receipt(case,method,transcript):
    r=next_step(case,method,transcript)
    return {"record":r,"sha256":digest(r)}
