"""Compare durable mutual capacity with loan dependence and exit-control risk."""
from copy import deepcopy
from itertools import combinations
from predictive_revision import digest
from value_capacity_v54 import replay_parent,explore,safe,text
from value_ecosystem_v52 import bits
from shared_principles_v37 import _current

SCHEMA="ARIO_208_MUTUAL_CAPACITY_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def profiles(z):return {tuple(x) for x in z["current_profiles"]}
def serial(s):return [list(x) for x in sorted(s)]
def roster(xs,roles):
    if not isinstance(xs,list) or len(xs)!=len(set(xs)) or not set(xs)<=set(roles):raise ValueError("Invalid capability roster")
    return set(xs)
def assess(models,p,ph,old,oh,plan,h,result,rh,parties,contracts,*,horizon,budget,learning_budget,unrepresented):
    roles,tables=replay_parent(models,p,ph,old,oh,plan,h,result,rh)
    if type(horizon) is not int or not 2<=horizon<=8 or type(budget) is not int or not 0<=budget<=3 or type(learning_budget) is not int or not 0<=learning_budget<=2:raise ValueError("Bounded budgets")
    if not isinstance(parties,dict) or len(parties)!=2 or not all(text(x) for x in parties):raise ValueError("Two declared parties required")
    if not isinstance(unrepresented,list) or not all(text(x) for x in unrepresented) or len(set(unrepresented))!=len(unrepresented) or set(unrepresented)&set(parties):raise ValueError("Invalid coverage")
    for a in parties.values():
        if set(a)!={"initial","owned","self_learning","floors"} or len(a["initial"])!=2:raise ValueError("Invalid party")
        s=bits(a["initial"][0])+bits(a["initial"][1])
        own=roster(a["owned"],roles);selflearn=roster(a["self_learning"],roles)
        if len(own)>2 or own&selflearn:raise ValueError("Invalid owned capabilities")
        fs=a["floors"]
        if not isinstance(fs,dict) or not set(fs)<=set(roles) or any(type(v) is not int or v not in (0,1) for v in fs.values()) or not safe(s,{roles.index(k):v for k,v in fs.items()}):raise ValueError("Invalid floor")
    if not isinstance(contracts,list) or not 1<=len(contracts)<=8:raise ValueError("Contract bound")
    ids=set()
    for c in contracts:
        if set(c)!={"id","source_ref","terms"} or not text(c["id"]) or not text(c["source_ref"]) or c["id"] in ids or set(c["terms"])!=set(parties):raise ValueError("Invalid contract")
        ids.add(c["id"])
        for who,t in c["terms"].items():
            other=next(x for x in parties if x!=who)
            if set(t)!={"learn","loan","surrender","cost","permission","exit"}:raise ValueError("Invalid terms")
            own=set(parties[who]["owned"]);donor=set(parties[other]["owned"])
            l,b,z=(roster(t[k],roles) for k in ("learn","loan","surrender"))
            if not (l|b)<=donor or (l|b)&own or l&b or not z<=own or len((own-z)|l|b)>2:raise ValueError("Unsupported transfer")
            if type(t["cost"]) is not int or not len(l|b)<=t["cost"]<=learning_budget:raise ValueError("Learning cost or budget")
            if t["permission"] not in ("declared_yes","declared_no","unknown") or t["exit"] not in ("free","other_approval","unknown"):raise ValueError("Invalid declaration")
    reports={}
    for cid,table in tables.items():
        cache={}
        def run(who,owned):
            key=(who,tuple(sorted(owned)))
            if key not in cache:
                a=parties[who]
                cache[key]=explore(table,bits(a["initial"][0])+bits(a["initial"][1]),roles,list(key[1]),horizon,budget,{roles.index(k):v for k,v in a["floors"].items()})
            return cache[key]
        solo={}
        for who,a in parties.items():
            controls=[]
            for n in range(min(learning_budget,len(a["self_learning"]),2-len(a["owned"]))+1):
                for x in combinations(sorted(a["self_learning"]),n):
                    z=run(who,set(a["owned"])|set(x))
                    controls.append({"self_learned":list(x),"cost":n,"profiles":z["current_profiles"],"witnesses":z["minimum_cost_witnesses"]})
            solo[who]={"profiles":serial({tuple(x) for v in controls for x in v["profiles"]}),"controls":controls}
        rows=[]
        for c in contracts:
            people={}
            for who,t in c["terms"].items():
                own=set(parties[who]["owned"]);retained=(own-set(t["surrender"]))|set(t["learn"]);supported=retained|set(t["loan"])
                before={tuple(x) for x in solo[who]["profiles"]}
                with_peer=run(who,supported);after_exit=run(who,retained)
                a,b=profiles(with_peer),profiles(after_exit)
                people[who]={"owned_after_exit":sorted(retained),"with_peer_profiles":serial(a),"after_exit_profiles":serial(b),
                    "new_independent":serial(b-before),"lost_independent":serial(before-b),"support_only":serial(a-b),
                    "exit":t["exit"],"permission":t["permission"],"with_peer_witnesses":with_peer["minimum_cost_witnesses"],
                    "after_exit_witnesses":after_exit["minimum_cost_witnesses"],"independent_strict_expansion":bool(before and b>before),
                    "research_question":"Can retained capabilities actually be exercised independently after withdrawal?"}
            denied=any(t["permission"]=="declared_no" for t in c["terms"].values())
            unknown=bool(unrepresented) or any(t["permission"]=="unknown" or t["exit"]=="unknown" for t in c["terms"].values())
            gated=any(t["exit"]=="other_approval" for t in c["terms"].values())
            mutual=all(t["independent_strict_expansion"] for t in people.values())
            dependent=any(t["support_only"] for t in people.values())
            lost=any(t["lost_independent"] for t in people.values())
            status=("DECLARED_PERMISSION_DENIED" if denied else "UNRESOLVED_COVERAGE_OR_PERMISSION" if unknown else
                    "EXIT_CONTROL_RISK" if gated else "INDEPENDENT_OPPORTUNITY_LOSS" if lost else
                    "MUTUAL_INDEPENDENT_EXPANSION_WITH_SUPPORT_DEPENDENCE" if mutual and dependent else
                    "MUTUAL_INDEPENDENT_EXPANSION" if mutual else "SUPPORT_DEPENDENT_GAIN" if dependent else "NO_MUTUAL_EXPANSION_WITNESS")
            rows.append({"contract_id":c["id"],"parties":people,"status":status,"mutual_expansion":mutual,
                         "support_dependence":dependent,"exit_control_risk":gated,"independent_loss":lost})
        reports[cid]={"solo":solo,"contracts":rows}
    return wrap({"schema":SCHEMA,"parent_plan_sha256":h,"parent_result_sha256":rh,"parties":deepcopy(parties),
                 "contracts":deepcopy(contracts),"horizon":horizon,"budget":budget,"learning_budget":learning_budget,
                 "unrepresented":deepcopy(unrepresented),"reports":reports,
                 "scope":"PER_PARTICIPANT_REACHABILITY_UNION_NOT_JOINT_REALIZATION; DECLARED_TRANSFER_CONTRACTS",
                 "consent":"NOT_AUTHENTICATED","action_authorized":False})

def review(models,p,ph,old,oh,plan,h,result,rh,assessment,ah,contract_id,histories):
    r=assessment["record"]
    if assessment["sha256"]!=ah or digest(r)!=ah or assess(models,p,ph,old,oh,plan,h,result,rh,r["parties"],r["contracts"],horizon=r["horizon"],budget=r["budget"],learning_budget=r["learning_budget"],unrepresented=r["unrepresented"])!=assessment:
        raise ValueError("Assessment does not replay")
    if contract_id not in {c["id"] for c in r["contracts"]}:raise ValueError("Unknown contract")
    prop={"assessment_sha256":ah,"contract_id":contract_id,"meaning":"REVIEW_DECLARED_MUTUAL_CAPACITY_NOT_ACTION_AUTHORITY"}
    states=_current(histories,sorted(r["parties"]),"mutual-capacity:"+contract_id,digest(prop))
    ss={x["state"] for x in states.values()}
    status="DISSENT_RETAINED" if "DISSENT" in ss else "DECLARED_RESEARCH_ENDORSEMENT" if ss=={"DECLARED_ENDORSEMENT"} and not r["unrepresented"] else "UNRESOLVED"
    return wrap({"schema":"ARIO_208_MUTUAL_CAPACITY_REVIEW_V1","proposition":prop,"participants":states,"status":status,
                 "unrepresented":r["unrepresented"],"consent":"NOT_AUTHENTICATED","action_authorized":False})
