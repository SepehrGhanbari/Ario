"""Finite temporal value ecosystem; exact declared transitions, research only."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product,permutations
from predictive_revision import digest
from value_relations_v51 import study

SCHEMA="ARIO_208_VALUE_ECOSYSTEM_V1"
STATES=tuple(product((0,1),repeat=3))
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=200
def bits(x):
    if not isinstance(x,list) or len(x)!=3 or any(type(b) is not int or b not in (0,1) for b in x):
        raise ValueError("Invalid binary state")
    return tuple(x)
def parent(models,p,h):
    r=p["record"]
    if p["sha256"]!=h or digest(r)!=h or study(models,r["roles"],r["context"],r["observed"],allowed=r["allowed"],budget=r["budget"],history=r["history"])!=p:
        raise ValueError("Parent causal study does not replay")
    return r
def read_episode(e,regimes):
    if not isinstance(e,dict) or set(e)!={"id","source_ref","regime","state","next_state","mode"}:
        raise ValueError("Invalid episode")
    if not text(e["id"]) or not text(e["source_ref"]) or e["regime"] not in regimes or e["mode"] not in ("natural","synthetic_clamp"):
        raise ValueError("Invalid episode scope")
    return bits(e["state"]),bits(e["next_state"])

def attractor(table,s):
    seen={};path=[]
    while s not in seen:
        seen[s]=len(path);path.append(s);s=table[s]
    cyc=path[seen[s]:]
    canon=min(tuple(cyc[i:]+cyc[:i]) for i in range(len(cyc)))
    return canon,seen[s]
def means(cycle):
    return [F(sum(s[i] for s in cycle),len(cycle)) for i in range(3)]
def profile(table,roles):
    cycles={};edges=[]
    for s in STATES:
        c,n=attractor(table,s)
        cycles.setdefault(c,[]).append({"state":list(s),"transient_steps":n})
    attractors=[]
    for c,basin in sorted(cycles.items()):
        flips=[]
        for s in c:
            for i in range(3):
                pert=tuple(1-b if j==i else b for j,b in enumerate(s))
                target,_=attractor(table,pert)
                if target!=c:flips.append({"state":list(s),"flipped":roles[i],"destination":[list(x) for x in target]})
        attractors.append({"cycle":[list(x) for x in c],"period":len(c),"basin":basin,
            "mean_indicators":[str(x) for x in means(c)],"one_bit_basin_exits":flips,
            "kind":"FIXED_POINT" if len(c)==1 else "PERIODIC_ATTRACTOR"})
    signed={}
    for i,j in product(range(3),repeat=2):
        ds=set()
        for s in STATES:
            if s[i]:continue
            hi=tuple(1 if k==i else b for k,b in enumerate(s))
            ds.add(table[hi][j]-table[s][j])
        if ds!={0}:
            signs=sorted(ds-{0});signed[i,j]=signs
            edges.append({"from":roles[i],"to_next":roles[j],"controlled_differences":sorted(ds),
                          "kind":"MIXED" if len(signs)>1 else "POSITIVE" if signs[0]>0 else "NEGATIVE"})
    loops=[]
    for n in range(1,4):
        for cyc in permutations(range(3),n):
            if cyc[0]!=min(cyc):continue
            links=list(zip(cyc,cyc[1:]+cyc[:1]))
            if any(k not in signed for k in links):continue
            vals={1}
            for k in links:vals={a*b for a in vals for b in signed[k]}
            loops.append({"roles":[roles[i] for i in cyc],"signs":sorted(vals),
                          "kind":"MIXED_CONTEXTUAL" if len(vals)>1 else "POSITIVE_FEEDBACK_PATTERN" if 1 in vals else "NEGATIVE_FEEDBACK_PATTERN"})
    return {"edges":edges,"loops":loops,"attractors":attractors,
            "meaning":"FUNCTIONAL_SIGNS_NOT_PROOF_OF_HARM_OR_BENEFIT"}

def prepare(models,p,ph,roles,regimes,training,*,allowed,budget,history=()):
    pr=parent(models,p,ph)
    if not isinstance(roles,list) or len(roles)!=3 or len(set(roles))!=3 or not set(roles)<=set(pr["roles"]):
        raise ValueError("Three explicit parent indicators required")
    if not isinstance(regimes,list) or not 1<=len(regimes)<=3 or any(not text(x) for x in regimes) or len(set(regimes))!=len(regimes):
        raise ValueError("Invalid regimes")
    if not isinstance(allowed,list) or len(set(allowed))!=len(allowed) or not set(allowed)<=set(regimes) or type(budget) is not int or not 0<=budget<=24:
        raise ValueError("Invalid synthetic probe budget/permission")
    if not isinstance(training,list) or not 1<=len(training)<=128 or len(history)>budget:
        raise ValueError("Evidence bound")
    cells={g:{} for g in regimes};clamps={g:set() for g in regimes};ids=set();refs=set();trace=[]
    def add(e):
        s,y=read_episode(e,regimes)
        if e["id"] in ids or e["source_ref"] in refs:raise ValueError("Repeated evidence")
        ids.add(e["id"]);refs.add(e["source_ref"])
        g=e["regime"];cells[g].setdefault(s,{}).setdefault(y,[]).append(e["id"])
        if e["mode"]=="synthetic_clamp":clamps[g].add(s)
    for e in training:add(e)
    def candidates(g):
        if any(len(v)>1 for v in cells[g].values()):return None
        known={s:next(iter(v)) for s,v in cells[g].items()}
        missing=[s for s in STATES if s not in known]
        if len(missing)>2:return [] # explicit abstention, no truncation
        return [{**known,**dict(zip(missing,ys))} for ys in product(STATES,repeat=len(missing))]
    def choose():
        if len(trace)>=budget:return None
        options=[]
        for g in sorted(allowed):
            cs=candidates(g)
            if cs is None:continue
            for s in STATES:
                if s in clamps[g]:continue
                ys=sorted({c[s] for c in cs}) if cs else list(STATES)
                # Exact uniform completion class size; unseen state gives
                # eight possible predictions. No assumed empirical prior.
                options.append((-len(ys),g,s,ys))
        if not options:return None
        _,g,s,ys=min(options)
        return {"regime":g,"state":list(s),"possible_next":[list(y) for y in ys],
                "purpose":"DISTINGUISH_OR_MEASURE_MISSING_TRANSITION" if len(ys)>1 else "FALSIFICATION",
                "cost":1,"action_authorized":False}
    for item in history:
        q=choose()
        if q is None or not isinstance(item,dict) or set(item)!={"probe_sha256","episode"} or item["probe_sha256"]!=digest(q):
            raise ValueError("Unbound probe")
        e=item["episode"]
        if e["regime"]!=q["regime"] or e["state"]!=q["state"] or e["mode"]!="synthetic_clamp":
            raise ValueError("Probe scope mismatch")
        add(e);trace.append({"probe":q,"episode":deepcopy(e)})
    reports={}
    for g in regimes:
        cs=candidates(g)
        collision=[{"state":list(s),"outcomes":[{"next":list(y),"ids":ids} for y,ids in sorted(v.items())]}
                   for s,v in sorted(cells[g].items()) if len(v)>1]
        unique=cs is not None and len(cs)==1
        table=cs[0] if unique else None
        reports[g]={"status":"STATE_REPRESENTATION_COLLISION" if cs is None else "INSUFFICIENT_COVERAGE" if not cs else "RIVAL_TRANSITIONS" if not unique else "UNIQUE_TABLE_IN_GRAMMAR",
                    "candidate_count":None if cs is None or not cs else len(cs),"observed_states":len(cells[g]),
                    "clamped_states":len(clamps[g]),"collisions":collision,
                    "rival_table_digests":[digest([[list(s),list(c[s])] for s in STATES]) for c in cs] if cs else [],
                    "table":[[list(s),list(table[s])] for s in STATES] if unique else None,
                    "profile":profile(table,roles) if unique else None}
    return wrap({"schema":SCHEMA,"parent_sha256":ph,"roles":roles,"regimes":regimes,"training":deepcopy(training),
                 "allowed":allowed,"budget":budget,"history":deepcopy(list(history)),"trace":trace,"reports":reports,
                 "next_probe":choose(),"parent_role_semantics":"DECLARED_ALIGNMENT_NOT_TRANSFER_OF_CAUSAL_LAW",
                 "scope":"DETERMINISTIC_FIRST_ORDER_BINARY_STATE_FIXED_REGIME; COMPLETE_ENUMERATION_WHEN_AT_MOST_TWO_ROWS_MISSING",
                 "causal_status":"SYNTHETIC_CONTRACT_ONLY","normative_status":"NOT_ESTABLISHED","action_authorized":False})
def checked(models,p,ph,plan,h):
    r=plan["record"]
    if plan["sha256"]!=h or digest(r)!=h or prepare(models,p,ph,r["roles"],r["regimes"],r["training"],allowed=r["allowed"],budget=r["budget"],history=r["history"])!=plan:
        raise ValueError("Plan does not replay")
    return r
def revise(models,p,ph,plan,h,observation):
    r=checked(models,p,ph,plan,h)
    return prepare(models,p,ph,r["roles"],r["regimes"],r["training"],allowed=r["allowed"],budget=r["budget"],history=r["history"]+[observation])
def forecast(models,p,ph,plan,h,initial,schedule,*,pulse):
    r=checked(models,p,ph,plan,h);s=bits(initial)
    if not isinstance(schedule,list) or not 2<=len(schedule)<=16 or any(g not in r["regimes"] for g in schedule):
        raise ValueError("Invalid temporal schedule")
    if not isinstance(pulse,dict) or set(pulse)!={"role","value"} or pulse["role"] not in r["roles"] or type(pulse["value"]) is not int or pulse["value"] not in (0,1):
        raise ValueError("Invalid hypothetical initial pulse")
    if any(r["reports"][g]["table"] is None for g in schedule):
        return wrap({"schema":"ARIO_208_VALUE_FORECAST_V1","plan_sha256":h,"status":"UNRESOLVED_TRANSITION_RIVALS","action_authorized":False})
    tables={g:{tuple(a):tuple(b) for a,b in r["reports"][g]["table"]} for g in set(schedule)}
    i=r["roles"].index(pulse["role"]);a=s;b=tuple(pulse["value"] if j==i else v for j,v in enumerate(s));aa=[a];bb=[b]
    for g in schedule:
        a=tables[g][a];b=tables[g][b];aa.append(a);bb.append(b)
    ca,_=attractor(tables[schedule[-1]],a);cb,_=attractor(tables[schedule[-1]],b)
    delta=[b[i]-a[i] for a,b in zip(aa,bb)]
    long=[y-x for x,y in zip(means(ca),means(cb))]
    return wrap({"schema":"ARIO_208_VALUE_FORECAST_V1","plan_sha256":h,"initial":initial,"schedule":schedule,"pulse":pulse,
                 "baseline":[list(x) for x in aa],"pulse_path":[list(x) for x in bb],"same_indicator_delta":delta,
                 "late_attractor_delta":[str(x) for x in long],
                 "short_gain_long_loss":any(x>0 for x in delta[:2]) and long[i]<0,
                 "baseline_terminal_cycle":[list(x) for x in ca],"pulse_terminal_cycle":[list(x) for x in cb],
                 "status":"CONDITIONAL_FORECAST","late_assumption":"FINAL_REGIME_PERSISTS_INDEFINITELY",
                 "action_authorized":False})
