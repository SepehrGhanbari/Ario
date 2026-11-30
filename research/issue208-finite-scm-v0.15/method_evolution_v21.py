"""v0.21: evolve symbolic method families and route by shared evidence.

A failure produces a residual function and an expanded span. All methods
receive the same retained measurements during routing; no target law enters
the planner. Conditional predictions are not universal guarantees.
"""
from method_synthesis_v20 import _check,_mask,_basis,_span,_anf,_degree_two,_conjunction,_records,validate as prior_validate
from concept_revision_v16 import grid,profile
from predictive_revision import digest

SCHEMA="ARIO_208_METHOD_EVOLUTION_V1"
POLICIES=("portfolio","parent_only","child_only","degree_two","conjunction","unrestricted")

def evolve(parent,h,protocol,protocol_digest,tasks):
    """Replay the frozen v0.20 rejection before constructing a child."""
    old,roles,basis=_check(parent,h)
    tasks=tuple(tasks)
    result=prior_validate(parent,h,protocol,protocol_digest,tasks)
    if result["status"]!="RESEARCH_METHOD_REJECTED":
        return {"status":"NO_REVISION_TRIGGER","record":None,"action_authorized":False}
    evidence=_records(tasks,roles)
    known=_span(basis)
    residuals=[]
    for e in evidence:
        y=e["profile_mask"]
        if y in known:continue
        nearest=min(known,key=lambda x:((x^y).bit_count(),x))
        residuals.append({"task_id":e["task_id"],"evidence_sha256":e["sha256"],
                          "parent_approximation":nearest,"residual_mask":y^nearest})
    if not residuals:
        return {"status":"NO_STRUCTURAL_RESIDUAL","record":None,"action_authorized":False}
    rb=_basis(x["residual_mask"] for x in residuals)
    child=_basis((*basis,*rb))
    if len(child)>8:
        return {"status":"CHILD_GRAMMAR_EXHAUSTED","record":None,"action_authorized":False}
    rec={"schema":SCHEMA,"roles":list(roles),"parent_sha256":h,
         "parent_basis":list(basis),"residual_basis":list(rb),"child_basis":list(child),
         "child_anf":[_anf(x,len(roles)) for x in child],
         "parents":["v0.20_learned_span","failure_residual_span"],
         "lineage_operation":"GF2_SPAN_JOIN","residuals":residuals,
         "revision_evidence":evidence,"prior_rejection_sha256":digest(result),
         "prior_protocol_sha256":protocol_digest,"training":old["training"],
         "candidate_counts":{"parent":len(known),"residual":2**len(rb),"child":2**len(child)},
         "completeness":"UNVERIFIED","action_authorized":False}
    return {"status":"CHILD_METHOD_FROZEN","record":rec,"sha256":digest(rec),"action_authorized":False}

def _checked(evolution,h):
    r=evolution["record"]
    if r["schema"]!=SCHEMA or digest(r)!=h or evolution["sha256"]!=h:
        raise ValueError("Evolution digest mismatch")
    if tuple(r["child_basis"])!=_basis((*r["parent_basis"],*r["residual_basis"])):
        raise ValueError("Child derivation mismatch")
    return r

def _classes(r):
    roles=tuple(r["roles"])
    return {"parent":_span(r["parent_basis"]),"residual":_span(r["residual_basis"]),
            "child":_span(r["child_basis"]),"degree_two":_degree_two(roles),
            "conjunction":_conjunction(roles)}

def plan(evolution,h,task_id,*,budget,history=(),allowed=None,policy="portfolio"):
    """Replay a common measurement history and switch representations on conflict.

    Portfolio preference: parent, child, degree-two, unrestricted. Residual
    and conjunction are explicit shadow competitors in the diagnostic trace.
    Predictions use the broadest learned surviving class (child) while routing
    through parent when possible, to avoid silently asserting parent-only bits.
    """
    r=_checked(evolution,h)
    if policy not in POLICIES:raise ValueError("Unknown policy")
    prior={e["task_id"] for e in (*r["training"],*r["revision_evidence"])}
    if type(task_id) is not str or not task_id or task_id in prior:raise ValueError("Fresh task required")
    n=1<<len(r["roles"])
    if type(budget) is not int or not 0<=budget<=n:raise ValueError("Invalid budget")
    allowed=tuple(range(n)) if allowed is None else tuple(allowed)
    if len(set(allowed))!=len(allowed) or any(type(i) is not int or not 0<=i<n for i in allowed):
        raise ValueError("Invalid allowed set")
    candidates=_classes(r);seen={};trace=[]
    static={"parent_only":"parent","child_only":"child","degree_two":"degree_two","conjunction":"conjunction","unrestricted":"unrestricted"}
    def active():
        if policy!="portfolio":return static[policy]
        return next((k for k in ("parent","child","degree_two") if candidates[k]),"unrestricted")
    def forecast(k,i):
        if i in seen:return seen[i]
        if k=="unrestricted" or not candidates[k]:return None
        vals={(v>>i)&1 for v in candidates[k]}
        return bool(next(iter(vals))) if len(vals)==1 else None
    def split(k,i):
        if k=="unrestricted":return 1
        vs=candidates[k];a=sum((v>>i)&1 for v in vs)
        return min(a,len(vs)-a)
    def choose():
        a=active()
        if len(seen)>=budget or (a!="unrestricted" and not candidates[a]):return None
        opts=[]
        for i in allowed:
            if i in seen:continue
            # First learn within active representation, then try a probe
            # that can contradict its consensus using the broader child.
            audit=split("child",i) if policy=="portfolio" and a=="parent" else 0
            opts.append((-split(a,i),-audit,i))
        return min(opts)[2] if opts else None
    for e in history:
        i=choose()
        if i is None or type(e["index"]) is not int or e["index"]!=i or type(e["label"]) is not bool:
            raise ValueError("Unexpected history")
        before=active(); y=e["label"]
        predictions={k:forecast(k,i) for k in candidates}
        seen[i]=y
        for k,v in candidates.items():
            candidates[k]=tuple(x for x in v if bool((x>>i)&1)==y)
        trace.append({"index":i,"label":y,"active_before":before,"active_after":active(),
                      "prior_predictions":predictions,"surviving_counts":{k:len(v) for k,v in candidates.items()}})
    a=active()
    predictor="child" if policy=="portfolio" and a=="parent" else a
    pred=[forecast(predictor,i) for i in range(n)]
    nxt=choose()
    rec={"evolution_sha256":h,"task_id":task_id,"policy":policy,"budget":budget,
         "allowed":list(allowed),"trace":trace,"active":a,"prediction_method":predictor,
         "predictions":pred,"next_index":nxt,"next_bits":list(grid(r["roles"])[nxt]) if nxt is not None else None,
         "surviving_counts":{k:len(v) for k,v in candidates.items()},
         "switches":sum(t["active_before"]!=t["active_after"] for t in trace),
         "status":"PROBE_PROPOSED" if nxt is not None else "EXACT_FULL_READBACK" if len(seen)==n else
                  "CONDITIONAL_COMPLETE" if None not in pred else "PARTIAL_OR_FALSIFIED",
         "action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def freeze(evolution,h,roster,*,budget):
    r=_checked(evolution,h)
    ids=tuple(roster);n=1<<len(r["roles"])
    if not 2<=len(ids)<=32 or any(type(x) is not str or not x for x in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid roster")
    if set(ids)&{e["task_id"] for e in (*r["training"],*r["revision_evidence"])}:raise ValueError("Evidence ID reuse")
    if type(budget) is not int or not 1<=budget<n:raise ValueError("Need unseen rows")
    rec={"evolution_sha256":h,"roster":sorted(ids),"budget":budget,"policies":list(POLICIES),
         "acceptance":"ZERO_UNSEEN_ERRORS_COMPLETE_AND_NO_WORSE_THAN_ALL_BASELINES_ON_CORRECT_UNSEEN",
         "action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def validate(evolution,h,protocol,ph,tasks):
    r=_checked(evolution,h);pr=protocol["record"]
    if protocol["sha256"]!=ph or digest(pr)!=ph or freeze(evolution,h,pr["roster"],budget=pr["budget"])["record"]!=pr:
        raise ValueError("Protocol mismatch")
    tasks=tuple(tasks);records=_records(tasks,tuple(r["roles"]))
    if [e["task_id"] for e in records]!=pr["roster"]:raise ValueError("Changed roster")
    used={tuple(e["model_digests"]) for e in (*r["training"],*r["revision_evidence"])}
    if any(tuple(e["model_digests"]) in used for e in records):raise ValueError("Evidence pair reused")
    totals={k:dict(correct=0,wrong=0,abstained=0,complete=0,probes=0,switches=0) for k in POLICIES}
    reports=[]
    for t in sorted(tasks,key=lambda x:x["task_id"]):
        y=profile(t,tuple(r["roles"]));entry={"task_id":t["task_id"],"policies":{}}
        for k in POLICIES:
            history=[]
            while True:
                p=plan(evolution,h,t["task_id"],budget=pr["budget"],history=history,policy=k)
                rr=p["record"];i=rr["next_index"]
                if i is None:break
                history.append({"index":i,"label":y[i]})
            seen={x["index"] for x in history};unseen=[i for i in range(len(y)) if i not in seen]
            v=rr["predictions"]
            score=dict(correct=sum(v[i] is not None and v[i]==y[i] for i in unseen),
                       wrong=sum(v[i] is not None and v[i]!=y[i] for i in unseen),
                       abstained=sum(v[i] is None for i in unseen),complete=int(tuple(v)==y),
                       probes=len(history),switches=rr["switches"])
            for key,val in score.items():totals[k][key]+=val
            entry["policies"][k]={"score":score,"forecast":p}
        reports.append(entry)
    p=totals["portfolio"]
    ok=p["wrong"]==0 and p["complete"]==len(tasks) and all(p["correct"]>=totals[k]["correct"] for k in POLICIES)
    strict=ok and all(p["correct"]>totals[k]["correct"] for k in POLICIES if k!="portfolio")
    return {"status":"PORTFOLIO_SUPPORTED_ON_ROSTER" if ok else "PORTFOLIO_REJECTED",
            "strict_superiority":strict,"totals":totals,"tasks":reports,
            "protocol_sha256":ph,"independence":"NOT_AUTHENTICATED",
            "runtime_registration":False,"action_authorized":False}
