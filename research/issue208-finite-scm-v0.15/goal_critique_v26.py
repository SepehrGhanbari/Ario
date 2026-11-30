"""v0.26: critique aspirational goals and synthesize less demanding alternatives.

All stakeholder effects and limits are declared scenarios, not observed
human preferences or actual consent. Retains v0.25 parent without rewriting.
"""
from itertools import combinations
from constructive_futures_v25 import _check as check_parent,_metrics,DIST,EVENT
from imagination_v24 import _checked as check_worlds
from latent_regime_v18 import _law
from predictive_revision import digest

SCHEMA="ARIO_208_GOAL_CRITIQUE_V1"

def _wrap(r):return {"record":r,"sha256":digest(r)}
def _read(x,h,schema):
    r=x["record"]
    if r["schema"]!=schema or digest(r)!=h or x["sha256"]!=h:raise ValueError("Digest mismatch")
    return r

def alternatives(worlds,wh,parent,ph):
    w=check_worlds(worlds,wh);p=check_parent(parent,ph)
    if p["worlds_sha256"]!=wh or p["horizon"]!=w["horizon"]:raise ValueError("Parent scope mismatch")
    n=w["horizon"];laws=[_law(x["future_law"],n) for x in w["worlds"]]
    ready={int(x.split(":")[1]) for x in p["initial_facts"] if x.startswith("access:")}
    base=_metrics(laws,tuple(sorted(ready)))
    if base!=p["baseline_metrics"]:raise ValueError("Parent baseline mismatch")
    costs=p["declared_costs"];out=[]
    def add(slots,goal,metrics):
        new=sorted(set(slots)-ready)
        actions=[]
        for i in new:
            actions.extend([{"kind":"design","slot":i},{"kind":"qualify","slot":i}])
        if goal:
            actions.append({"kind":"integrate","slots":list(slots)})
            actions.extend({"kind":"derive","capability":x} for x in goal)
        cost=sum(costs[a["kind"]] for a in actions)
        key={"slots":list(slots),"capabilities":goal}
        out.append({**key,"id":digest(key),"new_slots":new,"cost":cost,"actions":actions,
                    "distinct_laws":metrics["distinct_laws"] if goal and any(x!=EVENT for x in goal) else base["distinct_laws"],
                    "event_decidable":bool(base["event_decidable"] or EVENT in goal),
                    "origin":"NEW_PARTIAL_GOAL" if any(x.startswith("PARTIAL:") for x in goal) else "PARENT_GOAL" if goal else "NO_CHANGE",
                    "status":"HYPOTHETICAL"})
    add((),[],base)
    for size in range(1,n+1):
        for slots in combinations(range(n),size):
            met=_metrics(laws,slots);goals=[]
            if met["distinct_laws"]>base["distinct_laws"]:
                goals.append(DIST if met["distinct_laws"]==len(laws) else "PARTIAL:"+str(met["distinct_laws"]))
            if met["event_decidable"] and not base["event_decidable"]:goals.append(EVENT)
            for k in range(1,len(goals)+1):
                for g in combinations(goals,k):add(slots,list(g),met)
    return _wrap({"schema":SCHEMA,"worlds_sha256":wh,"parent_sha256":ph,"horizon":n,
                  "baseline":base,"candidates":sorted(out,key=lambda x:x["id"]),
                  "scope":"SINGLE_JOINT_OBSERVATION_DESIGN","action_authorized":False})

def _integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError("Invalid declared integer")
    return x

def _scenario(s,n):
    if set(s)!={"id","budget","permitted_new_slots","max_joint_width","stakeholders"} or type(s["id"]) is not str or not s["id"]:
        raise ValueError("Invalid scenario")
    _integer(s["budget"],0,1000);_integer(s["max_joint_width"],0,n)
    a=s["permitted_new_slots"]
    if len(set(a))!=len(a) or any(type(i) is not int or not 0<=i<n for i in a):raise ValueError("Invalid slot permission")
    people=s["stakeholders"]
    if not 1<=len(people)<=8:raise ValueError("Stakeholder roster required")
    for name,p in people.items():
        if type(name) is not str or not name or set(p)!={"law_gain","event_gain","new_slot_burden","joint_slot_burden","burden_limit","weight"}:
            raise ValueError("Invalid stakeholder")
        for k,v in p.items():_integer(v,0 if k!="weight" else 1,1000)
    return s

def critique(agenda,h,scenarios):
    """Compare futures under a declared uncertainty set, including doing nothing."""
    r=_read(agenda,h,SCHEMA);scenarios=tuple(scenarios)
    if not 1<=len(scenarios)<=8:raise ValueError("Scenario bound")
    scenarios=sorted((_scenario(s,r["horizon"]) for s in scenarios),key=lambda s:s["id"])
    if len({s["id"] for s in scenarios})!=len(scenarios):raise ValueError("Duplicate scenario")
    people=set(scenarios[0]["stakeholders"])
    if any(set(s["stakeholders"])!=people for s in scenarios):raise ValueError("Changed stakeholder roster")
    baseline=r["baseline"];rows=[]
    for c in r["candidates"]:
        effects=[];violations=[]
        for s in scenarios:
            if c["cost"]>s["budget"]:violations.append([s["id"],"BUDGET"])
            if not set(c["new_slots"])<=set(s["permitted_new_slots"]):violations.append([s["id"],"DECLARED_PERMISSION"])
            if len(c["slots"])>s["max_joint_width"]:violations.append([s["id"],"JOINT_WIDTH"])
            values={}
            for name,p in sorted(s["stakeholders"].items()):
                benefit=p["law_gain"]*(c["distinct_laws"]-baseline["distinct_laws"])+p["event_gain"]*int(c["event_decidable"] and not baseline["event_decidable"])
                burden=p["new_slot_burden"]*len(c["new_slots"])+p["joint_slot_burden"]*len(c["slots"])
                if burden>p["burden_limit"]:violations.append([s["id"],"STAKEHOLDER_BURDEN:"+name])
                values[name]={"benefit":benefit,"burden":burden,"net":benefit-burden}
            score=sum(s["stakeholders"][k]["weight"]*v["net"] for k,v in values.items())-c["cost"]
            effects.append({"scenario":s["id"],"stakeholders":values,"declared_score":score})
        rows.append({"candidate":c,"effects":effects,"violations":violations,
                     "worst_score":min(x["declared_score"] for x in effects),"feasible":not violations})
    feasible=[x for x in rows if x["feasible"]]
    # A Pareto frontier over cost and each stakeholder's benefit/burden in
    # every scenario, kept even if declared weighted preference ranks lower.
    def vector(x):
        return [-x["candidate"]["cost"]]+[v for e in x["effects"] for p in e["stakeholders"].values() for v in (p["benefit"],-p["burden"])]
    def dominates(a,b):
        va,vb=vector(a),vector(b)
        return all(x>=y for x,y in zip(va,vb)) and any(x>y for x,y in zip(va,vb))
    frontier=[x for x in feasible if not any(dominates(y,x) for y in feasible)]
    selected=min(frontier,key=lambda x:(-x["worst_score"],x["candidate"]["cost"],x["candidate"]["id"]))
    return _wrap({"schema":"ARIO_208_GOAL_ASSESSMENT_V1","agenda_sha256":h,
                  "scenarios":scenarios,"assessments":rows,
                  "pareto_ids":sorted(x["candidate"]["id"] for x in frontier),
                  "selected":selected,"decision_rule":"DECLARED_MAXIMIN_SCORE_THEN_COST",
                  "status":"NO_CHANGE_PREFERRED" if not selected["candidate"]["capabilities"] else "REVISED_FUTURE_PROPOSED",
                  "consent":"NOT_AUTHENTICATED","action_authorized":False})

def revise(agenda,h,previous,previous_digest,new_scenarios,*,evidence_id):
    """Keep both assessments and identify why the proposed future changed."""
    old=_read(previous,previous_digest,"ARIO_208_GOAL_ASSESSMENT_V1")
    if old["agenda_sha256"]!=h or critique(agenda,h,old["scenarios"])!=previous:
        raise ValueError("Previous assessment not reproduced")
    if type(evidence_id) is not str or not evidence_id:raise ValueError("Evidence reference required")
    new=critique(agenda,h,new_scenarios);nr=new["record"]
    a,b=old["selected"]["candidate"],nr["selected"]["candidate"]
    old_under_new=next(x for x in nr["assessments"] if x["candidate"]["id"]==a["id"])
    record={"schema":"ARIO_208_GOAL_REVISION_V1","agenda_sha256":h,
            "prior_assessment_sha256":previous_digest,"new_assessment_sha256":new["sha256"],
            "evidence_id":evidence_id,"evidence_status":"DECLARED_NOT_AUTHENTICATED",
            "prior_goal":a,"new_goal":b,"prior_under_new_conditions":old_under_new,
            "status":"GOAL_RETAINED" if a["id"]==b["id"] else "GOAL_WITHDRAWN" if not b["capabilities"] else "GOAL_REVISED",
            "new_assessment":new,"action_authorized":False}
    return _wrap(record)
