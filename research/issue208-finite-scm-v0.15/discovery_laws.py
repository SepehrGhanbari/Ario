"""Learn bounded transfer-selection rules from replayed cross-lineage outcomes."""
from fractions import Fraction
from concept_lineage import seal, require
from unknown_variable_v29 import digest, validate
from cross_lineage_abstraction import freeze_kinship, freeze_transfer, evaluate_transfer, fit, predict, text

SCHEMA = "ARIO_208_DISCOVERY_LAWS_V1"
AGENDA = "ARIO_208_DISCOVERY_AGENDA_V1"
FEATURES = ("negative_literal", "three_or_more_roles", "low_source_overlap",
            "three_or_more_required_roles")
SUCCESS = "JOINT_TRANSFER_BEATS_BOTH_PARENT_BASELINES"

def check(obj, expected, schema):
    r=obj["record"]
    require(r["schema"]==schema and digest(r)==expected==obj["sha256"],"digest mismatch")
    return r

def prepare(candidate):
    """Replay both parent histories; candidate is public and contains no target outcomes."""
    require(type(candidate) is dict and set(candidate)==
            {"id","histories","digests","alignment","target_task","mapping","cost","harm","feasibility"},
            "bad candidate")
    require(text(candidate["id"]) and type(candidate["cost"]) is int and 1<=candidate["cost"]<=100,
            "bad candidate identity/cost")
    require(candidate["harm"] is None or type(candidate["harm"]) is int and candidate["harm"]>=0,
            "bad harm")
    require(candidate["feasibility"] in ("DECLARED_FEASIBLE","UNKNOWN","UNAVAILABLE"),"bad feasibility")
    q=freeze_kinship(candidate["histories"],candidate["digests"],candidate["alignment"])
    r=q["record"]
    require(text(candidate["target_task"]) and candidate["target_task"] not in r["source_tasks"],
            "nonfresh target task")
    f=None; t=None
    if r["status"]=="SHARED_RULE_FROZEN":
        t=freeze_transfer(q,q["sha256"],candidate["target_task"],candidate["mapping"])
        rule=r["shared_rules"][0]
        a,b=({tuple(x["bits"]) for x in rows} for rows in r["source_rows"])
        f=[int(0 in rule),int(len(rule)>=3),int(2*len(a&b)<len(a|b)),
           int(sum(v is not None for v in rule)>=3)]
    return {"candidate":candidate,"kinship":q,"transfer":t,"features":f,
            "tasks":sorted(r["source_tasks"]+[candidate["target_task"]]),
            "source_ids":r["source_ids"],"source_refs":r["source_refs"]}

def reserve(prepared, seen_tasks, seen_ids, seen_refs, seen_candidates):
    c=prepared["candidate"]
    tasks=set(prepared["tasks"]); ids=set(prepared["source_ids"]); refs=set(prepared["source_refs"])
    require(c["id"] not in seen_candidates and not tasks&seen_tasks
            and not ids&seen_ids and not refs&seen_refs,"reused discovery identity")
    seen_candidates.add(c["id"]);seen_tasks.update(tasks);seen_ids.update(ids);seen_refs.update(refs)

def read(prepared,target):
    t=prepared["transfer"];q=prepared["kinship"]
    require(t is not None,"no frozen transferable structure")
    return evaluate_transfer(q,q["sha256"],t,t["sha256"],target)

def learn(cases):
    """Replay actual reports rather than trust a caller's success flag."""
    require(type(cases) is list and 1<=len(cases)<=64,"bad archive size")
    tasks,ids,refs,names=set(),set(),set(),set()
    retained=[]; examples=[]
    for x in cases:
        require(type(x) is dict and set(x)=={"candidate","target"},"bad archive case")
        p=prepare(x["candidate"])
        reserve(p,tasks,ids,refs,names)
        target=x["target"];_,_,_,target_ids=validate(target)
        require(not target_ids&ids,"reused target episode")
        ids.update(target_ids)
        result=read(p,target)
        rr=result["record"]
        label=None if rr["coverage"][0]!=rr["coverage"][1] else int(rr["status"]==SUCCESS)
        if label is not None:
            examples.append({"bits":p["features"],"outcome":label})
        retained.append({"case":x,"prepared":p,"result":result,"label":label})
    support=[sum(x["outcome"]==y for x in examples) for y in (0,1)]
    rules=fit(examples,len(FEATURES)) if min(support)>=2 else []
    status=("INSUFFICIENT_COMPLETE_EXPERIENCE" if min(support)<2 else
            "NO_LAW_IN_GRAMMAR" if not rules else
            "AMBIGUOUS_LAWS" if len(rules)>1 else "CONDITIONAL_DISCOVERY_LAW")
    return seal({"schema":SCHEMA,"status":status,"features":list(FEATURES),
                 "rules":rules,"support":support,"archive":retained,
                 "seen_signatures":sorted({tuple(x["bits"]) for x in examples}),
                 "seen_tasks":sorted(tasks),"seen_ids":sorted(ids),"seen_refs":sorted(refs),
                 "seen_candidates":sorted(names),"action_authorized":False,
                 "generalization":"UNVERIFIED"})

def agenda(memory,expected,candidates,*,budget,mode="exploit"):
    """Freeze priorities from public source histories only. One opportunity per policy."""
    m=check(memory,expected,SCHEMA)
    require(learn([x["case"] for x in m["archive"]])==memory,"archive does not replay")
    require(type(candidates) is list and 1<=len(candidates)<=32,"bad opportunity roster")
    require(type(budget) is int and 0<=budget<=100 and mode in ("exploit","explore"),"bad policy")
    tasks,ids,refs,names=map(set,(m["seen_tasks"],m["seen_ids"],m["seen_refs"],m["seen_candidates"]))
    rows=[]
    for c in candidates:
        p=prepare(c)
        reserve(p,tasks,ids,refs,names)
        f=p["features"]
        vals=sorted({predict(rule,f) for rule in m["rules"]}) if f is not None else []
        forecast=vals[0] if len(vals)==1 else None
        novel=f is not None and f not in m["seen_signatures"]
        eligible=(p["transfer"] is not None and c["cost"]<=budget and c["harm"]==0
                  and c["feasibility"]=="DECLARED_FEASIBLE")
        rows.append({"prepared":p,"forecast":forecast,"novel_signature":novel,
                     "law_disagreement":len(vals)>1,"eligible":eligible})
    eligible=[x for x in rows if x["eligible"]]
    def base(x):
        c=x["prepared"]["candidate"];return c["cost"],c["id"]
    def priority(x):
        if mode=="explore":
            return (not x["law_disagreement"],not x["novel_signature"],*base(x))
        return ({1:0,None:1,0:2}[x["forecast"]],*base(x))
    chosen=min(eligible,key=priority,default=None)
    baseline=min(eligible,key=base,default=None)
    return seal({"schema":AGENDA,"memory_sha256":expected,"mode":mode,"budget":budget,
                 "rows":rows,"selected":None if chosen is None else chosen["prepared"]["candidate"]["id"],
                 "cheapest_baseline":None if baseline is None else baseline["prepared"]["candidate"]["id"],
                 "selection_status":"NO_ELIGIBLE_OPPORTUNITY" if chosen is None else
                   "LEARNED_PRIORITY" if m["rules"] else "NO_LEARNED_RULE_COST_FALLBACK",
                 "action_authorized":False})

def verify_agenda(memory,expected,plan,plan_digest):
    p=check(plan,plan_digest,AGENDA)
    require(agenda(memory,expected,[x["prepared"]["candidate"] for x in p["rows"]],
                   budget=p["budget"],mode=p["mode"])==plan,"agenda does not replay")
    return p

def execute_readout(memory,expected,plan,plan_digest,target):
    """Read just the chosen opportunity; add result to the next archive."""
    p=verify_agenda(memory,expected,plan,plan_digest)
    require(p["selected"] is not None,"no selection")
    x=next(x["prepared"] for x in p["rows"] if x["prepared"]["candidate"]["id"]==p["selected"])
    _,_,_,new_ids=validate(target)
    all_source_ids=set(memory["record"]["seen_ids"])
    for row in p["rows"]:all_source_ids.update(row["prepared"]["source_ids"])
    require(not new_ids&all_source_ids,"target overlaps known source")
    result=read(x,target)
    updated=learn([a["case"] for a in memory["record"]["archive"]]+
                  [{"candidate":x["candidate"],"target":target}])
    return seal({"agenda_sha256":plan_digest,"result":result,"updated_memory":updated,
                 "action_authorized":False})

def benchmark(memory,expected,plan,plan_digest,targets):
    """Separate synthetic evaluation: all eligible targets; not a single-budget execution."""
    p=verify_agenda(memory,expected,plan,plan_digest)
    rows=[x["prepared"] for x in p["rows"] if x["eligible"]]
    names={x["candidate"]["id"] for x in rows}
    require(bool(rows) and type(targets) is dict and set(targets)==names,"need complete eligible roster")
    used=set(memory["record"]["seen_ids"])
    for x in p["rows"]:used.update(x["prepared"]["source_ids"])
    scores={}
    for x in rows:
        c=x["candidate"];target=targets[c["id"]];_,_,_,ids=validate(target)
        require(not ids&used,"benchmark evidence reuse")
        used.update(ids)
        r=read(x,target)["record"]
        require(r["coverage"][0]==r["coverage"][1],"incomplete benchmark grid")
        scores[c["id"]]={"success":int(r["status"]==SUCCESS),"cost":c["cost"],"status":r["status"]}
    selected=scores[p["selected"]];base=scores[p["cheapest_baseline"]]
    random_rate=Fraction(sum(x["success"] for x in scores.values()),len(scores))
    return seal({"agenda_sha256":plan_digest,"scores":scores,"selected":selected,
                 "cheapest":base,"uniform_expected_success":str(random_rate),
                 "strict_advantage_on_roster":selected["success"]>base["success"] and
                    selected["success"]>random_rate and selected["cost"]<=base["cost"],
                 "total_benchmark_cost":sum(x["cost"] for x in scores.values()),
                 "generalization":"UNVERIFIED","action_authorized":False})
