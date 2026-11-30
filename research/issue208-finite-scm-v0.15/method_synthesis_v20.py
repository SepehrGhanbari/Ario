"""v0.20: synthesize and challenge a reusable finite inference method.

A bounded GF(2) hypothesis language is learned from prior exact SCM profiles.
No Python execution of generated source, no automatic runtime promotion.
"""
from itertools import product, combinations
from concept_transfer import _roles, _matches
from concept_revision_v16 import grid, profile
from predictive_revision import digest

SCHEMA="ARIO_208_METHOD_V1"
METHODS=("learned_span","degree_two","conjunction","unrestricted")

def _xor(a,b):
    return a^b

def _mask(labels):
    return sum(int(x)<<i for i,x in enumerate(labels))

def _basis(vectors):
    pivots={}
    for x in sorted(set(vectors)):
        while x:
            p=x.bit_length()-1
            if p in pivots:x^=pivots[p]
            else:pivots[p]=x;break
    return tuple(pivots[p] for p in sorted(pivots))

def _span(basis):
    out=[0]
    for v in basis:out += [x^v for x in out]
    return tuple(sorted(out))

def _anf(mask,n):
    """Möbius transform: truth table to algebraic normal form over GF(2)."""
    a=[(mask>>i)&1 for i in range(1<<n)]
    for j in range(n):
        for i in range(1<<n):
            if i&(1<<j):a[i]^=a[i^(1<<j)]
    return [i for i,x in enumerate(a) if x]

def _degree_two(roles):
    n=len(roles)
    return _span(_basis(_mask([all(b[j] for j in subset) for b in grid(roles)])
                        for k in range(3) for subset in combinations(range(n),k)))

def _conjunction(roles):
    return tuple(sorted({_mask([_matches(t,b) for b in grid(roles)])
                         for t in product((None,0,1),repeat=len(roles))}|{0}))

def _records(tasks,roles):
    tasks=tuple(tasks)
    if not tasks or len(tasks)>32 or any(type(t["task_id"]) is not str or not t["task_id"] for t in tasks) or len({t["task_id"] for t in tasks})!=len(tasks):
        raise ValueError("Unique nonempty task IDs required")
    return sorted([{"task_id":t["task_id"],"sha256":digest(t),
                    "profile_mask":_mask(profile(t,roles)),
                    "model_digests":sorted(t["model_digests"])} for t in tasks],key=lambda x:x["task_id"])

def invent(tasks):
    """Construct a new symbolic hypothesis class; freeze before validation."""
    tasks=tuple(tasks)
    if not 3<=len(tasks)<=16:raise ValueError("Three to sixteen training tasks required")
    roles=_roles(tasks[0]["roles"])
    if not 2<=len(roles)<=4:raise ValueError("Two to four roles required")
    evidence=_records(tasks,roles)
    masks=[e["profile_mask"] for e in evidence]
    if len(set(masks))<2:raise ValueError("At least two distinct profiles required")
    basis=_basis(masks)
    # Bound the executable representation; a large span is not silently cut.
    if len(basis)>8:return {"status":"METHOD_GRAMMAR_EXHAUSTED","record":None,"action_authorized":False}
    symbolic=[{"truth_mask":v,"anf_monomial_masks":_anf(v,len(roles))} for v in basis]
    r={"schema":SCHEMA,"roles":list(roles),"training":evidence,"basis":symbolic,
       "language":"XOR_CLOSURE_OF_LEARNED_TRUTH_FUNCTIONS",
       "candidate_count":2**len(basis),"completeness":"UNVERIFIED","action_authorized":False}
    return {"status":"METHOD_CANDIDATE_FROZEN","record":r,"sha256":digest(r),"action_authorized":False}

def _check(method,h):
    r=method["record"]
    if r["schema"]!=SCHEMA or digest(r)!=h or method["sha256"]!=h:
        raise ValueError("Method digest mismatch")
    roles=_roles(r["roles"])
    basis=_basis(e["profile_mask"] for e in r["training"])
    if r["basis"]!=[{"truth_mask":v,"anf_monomial_masks":_anf(v,len(roles))} for v in basis] or r["candidate_count"]!=2**len(basis):
        raise ValueError("Method derivation mismatch")
    return r,roles,basis

def _class(name,roles,basis):
    if name=="learned_span":return _span(basis)
    if name=="degree_two":return _degree_two(roles)
    if name=="conjunction":return _conjunction(roles)
    if name=="unrestricted":return None
    raise ValueError("Unknown method")

def plan(method,expected_digest,task_id,*,name="learned_span",budget,history=(),allowed=None):
    """Public-only active inference; no target law. Predictions are conditional."""
    r,roles,basis=_check(method,expected_digest)
    if type(task_id) is not str or not task_id or task_id in {e["task_id"] for e in r["training"]}:
        raise ValueError("Fresh task ID required")
    n=1<<len(roles)
    if type(budget) is not int or not 0<=budget<=n:raise ValueError("Invalid probe budget")
    allowed=tuple(range(n)) if allowed is None else tuple(allowed)
    if len(set(allowed))!=len(allowed) or any(type(i) is not int or not 0<=i<n for i in allowed):
        raise ValueError("Invalid probe permissions")
    candidates=_class(name,roles,basis)
    seen={}
    trace=[]
    def forecast():
        if candidates is None:return [seen.get(i) for i in range(n)]
        if not candidates:return [None]*n
        return [bool((candidates[0]>>i)&1) if all(((v>>i)&1)==((candidates[0]>>i)&1) for v in candidates) else None for i in range(n)]
    def choose():
        if len(seen)>=budget or candidates==():return None
        options=[]
        for i in allowed:
            if i in seen:continue
            if candidates is None:split=1
            else:
                count=sum((v>>i)&1 for v in candidates);split=min(count,len(candidates)-count)
            options.append((-split,i))
        # Even after a unique candidate, spend remaining budget trying to falsify.
        return min(options)[1] if options else None
    for item in history:
        i=choose()
        if i is None or type(item["index"]) is not int or item["index"]!=i or type(item["label"]) is not bool:
            raise ValueError("Unexpected probe history")
        y=item["label"];seen[i]=y
        if candidates is not None:candidates=tuple(v for v in candidates if bool((v>>i)&1)==y)
        trace.append({"index":i,"label":y})
    pred=forecast();p=choose()
    status=("METHOD_FALSIFIED" if candidates==() else "PROBE_PROPOSED" if p is not None else
            "EXACT_FULL_READBACK" if len(seen)==n else
            "CONDITIONAL_FULL_PREDICTION" if None not in pred else "PARTIAL_PREDICTION")
    rec={"method_sha256":expected_digest,"name":name,"task_id":task_id,"budget":budget,"allowed":list(allowed),
         "trace":trace,"predictions":pred,"next_index":p,
         "next_bits":list(grid(roles)[p]) if p is not None else None,
         "candidate_count":2**(n-len(seen)) if candidates is None else len(candidates),
         "status":status,"action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def freeze(method,h,roster,*,budget):
    """Predeclare common evaluation IDs, probe permissions and promotion rule."""
    _,roles,_=_check(method,h);n=1<<len(roles)
    roster=tuple(roster)
    if not 2<=len(roster)<=32 or len(set(roster))!=len(roster) or any(type(x) is not str or not x for x in roster):
        raise ValueError("Unique validation roster required")
    if set(roster)&{e["task_id"] for e in method["record"]["training"]}:raise ValueError("Training ID reuse")
    if type(budget) is not int or not 1<=budget<n:raise ValueError("Validation budget must leave unseen rows")
    r={"method_sha256":h,"roster":sorted(roster),"budget":budget,"methods":list(METHODS),
       "acceptance":"ZERO_ERRORS_COMPLETE_ON_ALL_TASKS_AND_STRICTLY_MORE_UNSEEN_CORRECT_THAN_EACH_BASELINE",
       "action_authorized":False}
    return {"record":r,"sha256":digest(r)}

def validate(method,h,protocol,protocol_digest,tasks):
    """Same-author exact replay harness, evaluates unseen rows separately.

    Candidate selection sees no validation outcomes. An outside task can reject
    adoption even when the learned representation excels on in-class tasks.
    """
    r,roles,_=_check(method,h)
    pr=protocol["record"]
    if protocol["sha256"]!=protocol_digest or digest(pr)!=protocol_digest or pr!=freeze(method,h,pr["roster"],budget=pr["budget"])["record"]:
        raise ValueError("Protocol mismatch")
    tasks=tuple(tasks);records=_records(tasks,roles)
    if [x["task_id"] for x in records]!=pr["roster"]:raise ValueError("Incomplete or changed validation roster")
    train_pairs={tuple(e["model_digests"]) for e in r["training"]}
    if any(tuple(e["model_digests"]) in train_pairs for e in records):raise ValueError("Training model pair reused")
    totals={m:{"correct_unseen":0,"wrong_unseen":0,"abstained_unseen":0,"complete_tasks":0,"falsified_tasks":0,"probes":0} for m in METHODS}
    reports=[]
    for task in sorted(tasks,key=lambda t:t["task_id"]):
        labels=profile(task,roles);entry={"task_id":task["task_id"],"methods":{}}
        for m in METHODS:
            history=[]
            while True:
                p=plan(method,h,task["task_id"],name=m,budget=pr["budget"],history=history)
                k=p["record"]["next_index"]
                if k is None:break
                history.append({"index":k,"label":labels[k]})
            rr=p["record"];seen={e["index"] for e in history}
            unseen=[i for i in range(len(labels)) if i not in seen]
            pred=rr["predictions"]
            score={"correct_unseen":sum(pred[i] is not None and pred[i]==labels[i] for i in unseen),
                   "wrong_unseen":sum(pred[i] is not None and pred[i]!=labels[i] for i in unseen),
                   "abstained_unseen":sum(pred[i] is None for i in unseen),
                   "complete_tasks":int(None not in pred and tuple(pred)==labels),
                   "falsified_tasks":int(rr["status"]=="METHOD_FALSIFIED"),"probes":len(history)}
            for key,v in score.items():totals[m][key]+=v
            entry["methods"][m]={"score":score,"forecast":p}
        reports.append(entry)
    x=totals["learned_span"]
    accept=x["wrong_unseen"]==0 and x["complete_tasks"]==len(tasks) and all(x["correct_unseen"]>totals[m]["correct_unseen"] for m in METHODS if m!="learned_span")
    return {"status":"RESEARCH_METHOD_SUPPORTED_ON_DECLARED_ROSTER" if accept else "RESEARCH_METHOD_REJECTED",
            "method_sha256":h,"protocol_sha256":protocol_digest,"totals":totals,"tasks":reports,
            "independence":"NOT_AUTHENTICATED","generalization":"UNVERIFIED",
            "runtime_registration":False,"action_authorized":False}
