"""v0.54-values: bounded future capacity, not a scalar moral objective."""
from copy import deepcopy
from itertools import product
from predictive_revision import digest
from value_ecosystem_v52 import STATES,bits
from value_ecosystem_revision_v53 import evaluate,fit,feature

SCHEMA="ARIO_208_GENERATIVE_CAPACITY_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=200
def natural(table,s):return table[s]
def act(table,s,role):
    y=table[s]
    if role is None:return y
    return tuple(1-v if i==3+role else v for i,v in enumerate(y))
def safe(s,floors):return all(s[3+i]>=v for i,v in floors.items())
def replay_parent(models,p,ph,old,oh,plan,h,result,rh):
    r=result["record"]
    if result["sha256"]!=rh or digest(r)!=rh or evaluate(models,p,ph,old,oh,plan,h,r["holdout"])!=result:
        raise ValueError("Parent evaluation does not replay")
    if not r["survivors"]:raise ValueError("No supported temporal law")
    roles=plan["record"]["roles"];rows=plan["record"]["training"]
    tables={}
    for c in plan["record"]["candidates"]:
        if c["id"] not in r["survivors"]:continue
        f=c["feature"];t=fit(rows,roles,f)
        tables[c["id"]]={a+b:b+t[(b,feature(f,roles,a,b))] for a,b in product(STATES,repeat=2)}
    return roles,tables

def validate(roles,initial,policies,horizon,budget,floors):
    if not isinstance(initial,list) or len(initial)!=2:raise ValueError("Need previous and current state")
    s=bits(initial[0])+bits(initial[1])
    if type(horizon) is not int or not 2<=horizon<=8 or type(budget) is not int or not 0<=budget<=3:
        raise ValueError("Finite horizon/budget required")
    if not isinstance(floors,dict) or not set(floors)<=set(roles) or any(type(v) is not int or v not in (0,1) for v in floors.values()):
        raise ValueError("Explicit indicator floors required")
    fs={roles.index(k):v for k,v in floors.items()}
    if not safe(s,fs):raise ValueError("Initial state violates floor")
    if not isinstance(policies,list) or not 2<=len(policies)<=4:raise ValueError("Policy bound")
    ids=set()
    for a in policies:
        if not isinstance(a,dict) or set(a)!={"id","flip_roles","source_ref"} or not text(a["id"]) or not text(a["source_ref"]) or a["id"] in ids or a["id"]=="NATURAL":
            raise ValueError("Invalid declared policy")
        rs=a["flip_roles"]
        if not isinstance(rs,list) or len(rs)>2 or len(set(rs))!=len(rs) or not set(rs)<=set(roles):raise ValueError("Invalid role permission")
        ids.add(a["id"])
    return s,fs

def explore(table,s,roles,allowed,horizon,budget,fs):
    base=[s]
    for _ in range(horizon):base.append(natural(table,base[-1]))
    # Enumerate finite action sequences, pruning paths that violate a floor.
    # Every override costs one; no real execution or claimed causal effect.
    active=[((s,),(),0)];levels=[];pruned=0;recoverable=set()
    witnesses={};returns=[]
    choices=[None]+sorted(roles.index(x) for x in allowed)
    for t in range(1,horizon+1):
        nxt=[]
        for path,actions,cost in active:
            for a in choices:
                c=cost+int(a is not None)
                if c>budget:continue
                y=act(table,path[-1],a)
                if not safe(y,fs):
                    pruned+=1;continue
                seq=path+(y,);acts=actions+(None if a is None else roles[a],)
                nxt.append((seq,acts,c))
                # Full lag state returns to the reference at the same time.
                # Count only earlier divergent states, not harmless no-ops.
                if y==base[t] and c and any(x!=base[j] for j,x in enumerate(seq)):
                    for j,x in enumerate(seq[:-1]):
                        if x!=base[j]:recoverable.add((j,x))
                    if not returns:returns.append({"actions":list(acts),"states":[list(x) for x in seq],"cost":c,"return_step":t})
        active=nxt
        levels.append({"step":t,"full_states":len({x[0][-1] for x in active}),
                       "current_profiles":len({x[0][-1][3:] for x in active}),
                       "safe_paths":len(active)})
    endpoints=sorted({p[-1] for p,_,_ in active})
    for path,actions,c in active:
        key=path[-1]
        # Deterministic minimum-cost witness (stable enumeration for ties).
        if key not in witnesses or c<witnesses[key]["cost"]:
            witnesses[key]={"endpoint":list(key),"actions":list(actions),"states":[list(x) for x in path],"cost":c}
    return {"levels":levels,"endpoints":[list(x) for x in endpoints],
            "current_profiles":[list(x) for x in sorted({s[3:] for s in endpoints})],
            "minimum_cost_witnesses":[witnesses[x] for x in endpoints],
            "recoverable_state_time_pairs":[{"step":t,"state":list(s)} for t,s in sorted(recoverable)],
            "return_witnesses":returns,"pruned_floor_violations":pruned,
            "reference_path":[list(x) for x in base],
            "status":"CONDITIONAL_FINITE_REACHABILITY"}

def assess(models,p,ph,old,oh,plan,h,result,rh,initial,policies,*,horizon,budget,floors):
    roles,tables=replay_parent(models,p,ph,old,oh,plan,h,result,rh)
    s,fs=validate(roles,initial,policies,horizon,budget,floors)
    reports={}
    for cid,table in tables.items():
        base=explore(table,s,roles,[],horizon,budget,fs)
        baseline={tuple(x) for x in base["current_profiles"]}
        rows={}
        for a in policies:
            z=explore(table,s,roles,a["flip_roles"],horizon,budget,fs)
            novel=sorted({tuple(x) for x in z["current_profiles"]}-baseline)
            z["new_terminal_profiles"]=[list(x) for x in novel]
            z["research_questions"]=[{"profile":list(x),
                "question":"Can this previously unavailable profile be reached without violating the declared floors and can a return path be independently established?",
                "status":"HYPOTHETICAL_NOT_A_NEW_VALUE"} for x in novel]
            rows[a["id"]]=z
        reports[cid]={"baseline":base,"policies":rows}
    # No scalar score. Set intersection means reachability per model, NOT
    # that a single common action sequence is robust across models.
    comparisons=[]
    for a in policies:
        xs=[z["policies"][a["id"]] for z in reports.values()]
        sets=[{tuple(x) for x in z["new_terminal_profiles"]} for z in xs]
        comparisons.append({"id":a["id"],"novel_in_every_model":[list(x) for x in sorted(set.intersection(*sets))],
                            "novel_in_any_model":[list(x) for x in sorted(set.union(*sets))],
                            "recoverable_pair_counts":[len(z["recoverable_state_time_pairs"]) for z in xs]})
    return wrap({"schema":SCHEMA,"parent_plan_sha256":h,"parent_evaluation_sha256":rh,
                 "roles":roles,"initial":deepcopy(initial),"policies":deepcopy(policies),
                 "horizon":horizon,"budget":budget,"floors":deepcopy(floors),
                 "reports":reports,"comparisons":comparisons,
                 "scope":"DECLARED_FINITE_OVERRIDE_CONTRACTS; REACHABILITY_PER_MODEL_NOT_ROBUST_POLICY",
                 "new_moral_values":"NOT_ESTABLISHED","action_authorized":False})

def check_witness(models,p,ph,old,oh,plan,h,result,rh,assessment,ah,candidate_id,policy_id,endpoint,observation):
    a=assessment["record"]
    if assessment["sha256"]!=ah or digest(a)!=ah or assess(models,p,ph,old,oh,plan,h,result,rh,a["initial"],a["policies"],horizon=a["horizon"],budget=a["budget"],floors=a["floors"])!=assessment:
        raise ValueError("Assessment does not replay")
    if candidate_id not in a["reports"] or policy_id not in a["reports"][candidate_id]["policies"]:
        raise ValueError("Unknown witness scope")
    w=next((w for w in a["reports"][candidate_id]["policies"][policy_id]["minimum_cost_witnesses"] if w["endpoint"]==endpoint),None)
    if w is None:raise ValueError("Unknown endpoint")
    required={"assessment_sha256","witness_sha256","source_ref","states","actions"}
    if not isinstance(observation,dict) or set(observation)!=required or observation["assessment_sha256"]!=ah or observation["witness_sha256"]!=digest(w) or not text(observation["source_ref"]) or observation["actions"]!=w["actions"]:
        raise ValueError("Unbound observation")
    refs=set(plan["record"]["used_refs"])|{e[k] for e in result["record"]["holdout"] for k in ("source_ref","history_ref")}
    if observation["source_ref"] in refs:raise ValueError("Reused source reference")
    states=observation["states"]
    if not isinstance(states,list) or len(states)!=len(w["states"]):raise ValueError("Incomplete observed trajectory")
    for s in states:
        if not isinstance(s,list) or len(s)!=6:raise ValueError("Invalid pair state")
        bits(s[:3]);bits(s[3:])
    if states[0]!=w["states"][0]:raise ValueError("Initial state mismatch")
    wrong=[i for i,(x,y) in enumerate(zip(states,w["states"])) if x!=y]
    return wrap({"schema":"ARIO_208_GENERATIVE_WITNESS_CHECK_V1","assessment_sha256":ah,"witness":w,
                 "observation":deepcopy(observation),"counterexample_steps":wrong,
                 "status":"DECLARED_TRACE_REFUTES_WITNESS" if wrong else "DECLARED_TRACE_MATCHES_WITNESS",
                 "evidence":"CALLER_DECLARED_NOT_AUTHENTICATED","action_authorized":False})
