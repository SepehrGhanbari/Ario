"""v0.27: perspective-taking and co-created futures from declared preferences.

This module never infers a person's inner state. Profiles, boundaries and
representation scope are explicit scenario inputs; consent is unauthenticated.
"""
from constructive_futures_v25 import _check as check_parent
from goal_critique_v26 import _read,_wrap,SCHEMA as AGENDA_SCHEMA
from predictive_revision import digest

SCHEMA="ARIO_208_PERSPECTIVE_FUTURES_V1"
FEATURES=("knowledge","event","cost","new_slots","joint_width")
PROFILE_KEYS={"weights","limits"}
LIMIT_KEYS={"max_cost","max_new_slots","max_joint_width","minimum_satisfaction"}
SCENARIO_KEYS={"id","budget","permitted_new_slots","max_joint_width","participants","unrepresented"}

def _int(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError("Invalid integer")
    return x

def _scenario(s,n):
    if set(s)!=SCENARIO_KEYS or type(s["id"]) is not str or not s["id"]:
        raise ValueError("Invalid scenario")
    _int(s["budget"],0,1000);_int(s["max_joint_width"],0,n)
    slots=s["permitted_new_slots"]
    if len(set(slots))!=len(slots) or any(type(i) is not int or not 0<=i<n for i in slots):
        raise ValueError("Invalid global slot permissions")
    if not isinstance(s["participants"],dict) or not 2<=len(s["participants"])<=8:
        raise ValueError("At least two declared perspectives required")
    if not isinstance(s["unrepresented"],list) or len(set(s["unrepresented"]))!=len(s["unrepresented"]) or any(type(x) is not str or not x for x in s["unrepresented"]):
        raise ValueError("Invalid unrepresented scope")
    for name,p in s["participants"].items():
        if type(name) is not str or not name or set(p)!=PROFILE_KEYS or set(p["weights"])!=set(FEATURES) or set(p["limits"])!=LIMIT_KEYS:
            raise ValueError("Incomplete perspective profile")
        if any(type(v) is not int or v<0 for v in p["weights"].values()) or sum(p["weights"].values())!=1000:
            raise ValueError("Preference weights must be nonnegative and sum to 1000")
        q=p["limits"]
        _int(q["max_cost"],0,1000);_int(q["max_new_slots"],0,n);_int(q["max_joint_width"],0,n);_int(q["minimum_satisfaction"],0,1000)
    return s

def _features(candidate,baseline,max_gain,budget,n):
    gain=max(0,candidate["distinct_laws"]-baseline["distinct_laws"])
    return {"knowledge":1000 if max_gain==0 else min(1000,1000*gain//max_gain),
            "event":1000 if candidate["event_decidable"] else 0,
            "cost":1000 if budget==0 and candidate["cost"]==0 else max(0,1000-1000*candidate["cost"]//max(1,budget)),
            "new_slots":1000-1000*len(candidate["new_slots"])//max(1,n),
            "joint_width":1000-1000*len(candidate["slots"])//max(1,n)}

def _evaluate_candidate(c,features,s):
    violations=[]
    if c["cost"]>s["budget"]:violations.append("GLOBAL_BUDGET")
    if not set(c["new_slots"])<=set(s["permitted_new_slots"]):violations.append("GLOBAL_SLOT_PERMISSION")
    if len(c["slots"])>s["max_joint_width"]:violations.append("GLOBAL_JOINT_WIDTH")
    people={}
    for name,p in sorted(s["participants"].items()):
        lim=p["limits"];v=[]
        if c["cost"]>lim["max_cost"]:v.append("MAX_COST")
        if len(c["new_slots"])>lim["max_new_slots"]:v.append("MAX_NEW_SLOTS")
        if len(c["slots"])>lim["max_joint_width"]:v.append("MAX_JOINT_WIDTH")
        contributions={k:p["weights"][k]*features[k]//1000 for k in FEATURES}
        score=sum(contributions.values())
        if score<lim["minimum_satisfaction"]:v.append("MINIMUM_SATISFACTION")
        people[name]={"satisfaction":score,"minimum_satisfaction":lim["minimum_satisfaction"],
                      "accepted":not v,"violations":v,"contributions":contributions,
                      "declared_priorities":dict(p["weights"])}
    return {"candidate":c,"features":features,"participants":people,
            "global_violations":violations,
            "feasible":not violations and all(x["accepted"] for x in people.values()),
            "worst_satisfaction":min(x["satisfaction"] for x in people.values())}

def _dominates(a,b,names):
    av=[a["participants"][n]["satisfaction"] for n in names]
    bv=[b["participants"][n]["satisfaction"] for n in names]
    return all(x>=y for x,y in zip(av,bv)) and any(x>y for x,y in zip(av,bv))

def collaborate(agenda,h,scenario):
    r=_read(agenda,h,AGENDA_SCHEMA)
    s=_scenario(scenario,r["horizon"])
    baseline=r["baseline"];n=r["horizon"]
    max_gain=max((c["distinct_laws"]-baseline["distinct_laws"] for c in r["candidates"]),default=0)
    rows=[]
    for c in r["candidates"]:
        f=_features(c,baseline,max_gain,s["budget"],n)
        rows.append(_evaluate_candidate(c,f,s))
    feasible=[x for x in rows if x["feasible"]]
    names=sorted(s["participants"])
    frontier=[x for x in feasible if not any(_dominates(y,x,names) for y in feasible)]
    selected=min(frontier,key=lambda x:(-x["worst_satisfaction"],x["candidate"]["cost"],x["candidate"]["id"])) if frontier else None
    rankings={}
    for name in names:
        rankings[name]=[x["candidate"]["id"] for x in sorted(rows,key=lambda x:(-x["participants"][name]["satisfaction"],x["candidate"]["cost"],x["candidate"]["id"]))]
    conflicts=[]
    for i,a in enumerate(names):
        for b in names[i+1:]:
            divergent=[x["candidate"]["id"] for x in rows if x["participants"][a]["accepted"]!=x["participants"][b]["accepted"]]
            if rankings[a][0]!=rankings[b][0] or divergent:
                conflicts.append({"participants":[a,b],"preferred_future_ids":[rankings[a][0],rankings[b][0]],
                                  "different_acceptance_ids":divergent,
                                  "reason":"DECLARED_WEIGHTS_OR_BOUNDARIES_DIFFER"})
    rec={"schema":SCHEMA,"agenda_sha256":h,"scenario":s,"assessments":rows,
         "participant_rankings":rankings,"perspective_conflicts":conflicts,
         "pareto_ids":sorted(x["candidate"]["id"] for x in frontier),
         "selected":selected,
         "status":"NO_SHARED_FUTURE_WITHIN_DECLARED_OPTIONS" if not selected else
                  "PROVISIONAL_SHARED_FUTURE_INCOMPLETE_COVERAGE" if s["unrepresented"] else
                  "SHARED_FUTURE_WITHIN_DECLARED_SCOPE",
         "coverage":{"represented":names,"unrepresented":list(s["unrepresented"]),
                     "complete_claim":False},
         "consent":"NOT_AUTHENTICATED","decision_rule":"PARETO_THEN_MAXIMIN_DECLARED_SATISFACTION_THEN_COST",
         "action_authorized":False}
    return _wrap(rec)

def revise(agenda,h,previous,previous_digest,new_scenario,*,evidence_id):
    old=_read(previous,previous_digest,SCHEMA)
    if old["agenda_sha256"]!=h or collaborate(agenda,h,old["scenario"])!=previous:
        raise ValueError("Previous perspective assessment not reproducible")
    if type(evidence_id) is not str or not evidence_id:raise ValueError("Evidence reference required")
    new=collaborate(agenda,h,new_scenario);nr=new["record"]
    a=old["selected"]["candidate"] if old["selected"] else None
    b=nr["selected"]["candidate"] if nr["selected"] else None
    prior_under_new=next((x for x in nr["assessments"] if a and x["candidate"]["id"]==a["id"]),None)
    status="NO_PRIOR_SHARED_FUTURE" if a is None else "NO_SHARED_FUTURE" if b is None else "FUTURE_RETAINED" if a["id"]==b["id"] else "FUTURE_REVISED"
    return _wrap({"schema":"ARIO_208_PERSPECTIVE_REVISION_V1","agenda_sha256":h,
                  "prior_assessment_sha256":previous_digest,"new_assessment_sha256":new["sha256"],
                  "evidence_id":evidence_id,"evidence_status":"DECLARED_NOT_AUTHENTICATED",
                  "prior_future":a,"new_future":b,"prior_future_under_new_perspectives":prior_under_new,
                  "status":status,"new_assessment":new,"consent":"NOT_AUTHENTICATED",
                  "action_authorized":False})
