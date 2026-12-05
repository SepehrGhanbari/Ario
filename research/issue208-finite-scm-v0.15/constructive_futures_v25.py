"""v0.25: constructive imagination by backward planning over capability contracts.

Goals are derived from v0.24's hypothetical laws. Action effects and costs are
declared design assumptions, not measured engineering or actual permissions.
"""
from fractions import Fraction as F
from itertools import combinations
from heapq import heappush,heappop
from imagination_v24 import _checked,_project
from latent_regime_v18 import _law,_rows
from predictive_revision import digest

SCHEMA="ARIO_208_CONSTRUCTIVE_FUTURES_V1"
DIST="DISTINGUISH_RETAINED_WORLD_LAWS"
EVENT="RECOGNIZE_CONSECUTIVE_CONTEXT_CHANGES"
KINDS=("design","qualify","integrate","derive")
def _event(seq):
    return any(a!=b and b!=c for a,b,c in zip(seq,seq[1:],seq[2:]))

def _metrics(laws,indices):
    projections=[_rows(_project(law,indices)) for law in laws]
    groups={}
    for law in laws:
        for seq in law:
            key=tuple(seq[i] for i in indices)
            groups.setdefault(key,set()).add(_event(seq))
    return {"distinct_laws":len({digest(x) for x in projections}),
            "event_decidable":all(len(v)==1 for v in groups.values()),
            "ambiguous_event_observations":sum(len(v)>1 for v in groups.values())}

def invent(worlds,wh,*,ready_indices,costs):
    w=_checked(worlds,wh);n=w["horizon"]
    if not 3<=n<=6:raise ValueError("Unsupported horizon")
    ready=tuple(ready_indices)
    if len(set(ready))!=len(ready) or any(type(i) is not int or not 0<=i<n for i in ready):
        raise ValueError("Invalid ready indices")
    if set(costs)!=set(KINDS) or any(type(x) is not int or not 1<=x<=100 for x in costs.values()):
        raise ValueError("Positive declared costs required")
    ready=tuple(sorted(ready));laws=[_law(x["future_law"],n) for x in w["worlds"]]
    base=_metrics(laws,ready);initial={"access:"+str(i) for i in ready}
    if base["distinct_laws"]==len(laws):initial.add(DIST)
    if base["event_decidable"]:initial.add(EVENT)
    actions=[]
    def add(kind,name,needs,effects,slots):
        actions.append({"id":name,"kind":kind,"requires":sorted(needs),"adds":sorted(effects),
                        "slots":list(slots),"cost":costs[kind],"status":"HYPOTHETICAL_CONTRACT"})
    for i in range(n):
        if i in ready:continue
        add("design","design:"+str(i),[],["design:"+str(i)],(i,))
        add("qualify","qualify:"+str(i),["design:"+str(i)],["access:"+str(i)],(i,))
    designs=[]
    for k in range(1,n+1):
        for slots in combinations(range(n),k):
            metrics=_metrics(laws,slots)
            achievements=[]
            if metrics["distinct_laws"]==len(laws):achievements.append(DIST)
            if metrics["event_decidable"]:achievements.append(EVENT)
            if not achievements:continue
            key=",".join(map(str,slots));joint="joint:"+key
            designs.append({"slots":list(slots),"metrics":metrics,"achievements":achievements})
            add("integrate","integrate:"+key,["access:"+str(i) for i in slots],[joint],slots)
            for goal in achievements:add("derive","derive:"+goal+":"+key,[joint],[goal],slots)
    # Generate aspirational capabilities from actual gaps, not from a user goal ID.
    targets=sorted({x for d in designs for x in d["achievements"]}-initial)
    goals=[]
    for k in range(1,len(targets)+1):
        for items in combinations(targets,k):
            key={"capabilities":list(items)}
            goals.append({**key,"id":digest(key),"value":len(items),
                          "status":"IMAGINED_NOT_ACHIEVED"})
    rec={"schema":SCHEMA,"worlds_sha256":wh,"horizon":n,"world_count":len(laws),
         "baseline_metrics":base,"initial_facts":sorted(initial),"designs":designs,
         "actions":sorted(actions,key=lambda a:a["id"]),"goals":goals,
         "declared_costs":dict(costs),"semantics":"SIMULATED_CAPABILITY_CONTRACTS_ONLY",
         "action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def _check(futures,h):
    r=futures["record"]
    if r["schema"]!=SCHEMA or digest(r)!=h or futures["sha256"]!=h:
        raise ValueError("Future digest mismatch")
    return r

def _path(r,goal,budget,allowed,slots):
    """Uniform-cost search backwards over unmet prerequisites.

    Regression is valid for positive, monotone, single-effect contracts.
    Every returned path is replayed forward before reporting it.
    """
    initial=set(r["initial_facts"])
    acts=[a for a in r["actions"] if a["kind"] in allowed and set(a["slots"])<=slots]
    producers={}
    for a in acts:
        for f in a["adds"]:producers.setdefault(f,[]).append(a)
    start=tuple(sorted(set(goal["capabilities"])-initial))
    queue=[(0,(),start)];best={start:(0,())};visited=0
    while queue:
        cost,back,need=heappop(queue)
        if best[need]!=(cost,back):continue
        visited+=1
        if visited>50000:return {"status":"SEARCH_LIMIT","expanded":visited}
        if not need:
            ids=list(reversed(back));byid={a["id"]:a for a in acts};state=set(initial)
            for aid in ids:
                a=byid[aid]
                if not set(a["requires"])<=state:raise ValueError("Invalid backward plan")
                state.update(a["adds"])
            if not set(goal["capabilities"])<=state:raise ValueError("Goal not reached")
            return {"status":"SIMULATED_PATH_FOUND","actions":ids,"cost":cost,
                    "expanded":visited,"final_facts":sorted(state)}
        # Any unsatisfied fact must have a producer; branch over all possible
        # final actions, allowing joint resources to be shared across goals.
        choices={a["id"]:a for f in need for a in producers.get(f,[])}
        if any(not producers.get(f) for f in need):continue
        for a in choices.values():
            nc=cost+a["cost"]
            if nc>budget:continue
            nn=tuple(sorted(((set(need)-set(a["adds"]))|set(a["requires"]))-initial))
            nb=back+(a["id"],)
            if nn not in best or (nc,nb)<best[nn]:
                best[nn]=(nc,nb);heappush(queue,(nc,nb,nn))
    return {"status":"NO_PATH_WITHIN_DECLARED_CONTRACTS","expanded":visited}

def plan(futures,h,*,budget,allowed_kinds,allowed_slots):
    r=_check(futures,h)
    if type(budget) is not int or not 0<=budget<=1000:raise ValueError("Invalid budget")
    kinds=set(allowed_kinds);slots=set(allowed_slots)
    if not kinds<=set(KINDS) or any(type(i) is not int or not 0<=i<r["horizon"] for i in slots):
        raise ValueError("Invalid hypothetical permissions")
    results=[]
    for g in r["goals"]:
        results.append({"goal":g,**_path(r,g,budget,kinds,slots)})
    feasible=[x for x in results if x["status"]=="SIMULATED_PATH_FOUND"]
    selected=min(feasible,key=lambda x:(-x["goal"]["value"],x["cost"],x["goal"]["id"])) if feasible else None
    rec={"futures_sha256":h,"budget":budget,"allowed_kinds":sorted(kinds),"allowed_slots":sorted(slots),
         "alternatives":results,"selected":selected,
         "status":"CONSTRUCTIVE_FUTURE_PROPOSED" if selected else "NO_FEASIBLE_FUTURE",
         "action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def replay(futures,h,proposal,ph,outcomes):
    """Simulate a plan with externally supplied action outcomes; stop on failure.

    No capability is acquired by this function. All resulting facts stay in
    the hypothetical state, including those from successful outcomes.
    """
    r=_check(futures,h);p=proposal["record"]
    if digest(p)!=ph or proposal["sha256"]!=ph or p!=plan(futures,h,budget=p["budget"],allowed_kinds=p["allowed_kinds"],allowed_slots=p["allowed_slots"])["record"]:
        raise ValueError("Proposal mismatch")
    s=p["selected"]
    if s is None:raise ValueError("No selected path")
    outcomes=tuple(outcomes)
    if len(outcomes)>len(s["actions"]) or any(type(x) is not bool for x in outcomes):
        raise ValueError("Invalid simulated outcomes")
    state=set(r["initial_facts"]);byid={a["id"]:a for a in r["actions"]};trace=[];spent=0;failed=False
    for aid,ok in zip(s["actions"],outcomes):
        if failed:raise ValueError("Cannot continue failed path")
        a=byid[aid]
        if not set(a["requires"])<=state:raise ValueError("Prerequisite missing")
        spent+=a["cost"];trace.append({"action":aid,"simulated_success":ok})
        if ok:state.update(a["adds"])
        else:failed=True
    achieved=set(s["goal"]["capabilities"])<=state
    rec={"proposal_sha256":ph,"trace":trace,"simulated_facts":sorted(state),"spent":spent,
         "status":"SIMULATED_GOAL_REACHED" if achieved else "SIMULATED_PATH_FAILED" if failed else "SIMULATION_INCOMPLETE",
         "actual_capabilities_changed":False,"action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}
